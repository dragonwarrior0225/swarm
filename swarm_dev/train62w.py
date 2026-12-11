"""GPU training for the Sentinel detectors, revised for the 6.2 data (seed-checked seeds, the agent's own close-ups).

Same network, crops and augmentation as train_gpu.py. What changed, and why:

1. Hard-example mining. Every training crop's strongest false person response (the person heatmap's peak away from
   any person) is kept per frame as a running hardness. At each evaluation the hardest frames form a pool that
   supplies --hard of the crops until the next one. Panels, shadows, dogs and half-seen men that set the network off
   are what turn into wasted zooms and false alarms; uniform sampling shows them too rarely.
2. Crop edges. A man the crop cuts so that less than half of him is left was a plain negative before: the network was
   taught that part of a man is background. Now from 15 % to 50 % left, his area is ignored by the heatmap loss
   (neither person nor background); 50 % or more is boxed as before (clipped, as the judge boxes a man at a frame
   edge); under 15 % is background.
3. Validation as the agent decides. Zoom: the agent takes the strongest detection near the close-up's centre, and
   reports a person when that one is a person at or above its threshold (0.6 by day, 0.7 at night); the report is
   valid when its box overlaps a thief's body box by IoU >= 0.5 (any thief: the network cannot see the fence, the agent
   checks that). A report on anything else is a false alarm, and a centred thief without one is a miss. The checkpoint
   kept maximises hits - FA_W * false alarms at the agent's thresholds. Wide: hits - 0.1 * false detections at 0.4, as
   before, plus the share of thief frames found at the agent's zoom-request score 0.35.

  python train62.py --mode zoom --feed colour --train "data/c62/*.pkl.gz,..." --val "data/c62_val/*.pkl.gz" \
      --init models/zoom_f/best.pt --out models/zoom_g
"""

import argparse
import glob
import json
import math
import os
import random
import time
from multiprocessing import Pool

os.environ["DET_PNG"] = "1"

import numpy as np
import torch
import torch.nn.functional as F
from torch.utils.data import DataLoader, IterableDataset

from det import CLASSES, STRIDE, Net, decode, gaussian_radius, iou, load_frames

ap = argparse.ArgumentParser()
ap.add_argument("--mode", choices=["wide", "zoom"], required=True)
ap.add_argument("--feed", default="colour")
ap.add_argument("--when", default="all", choices=["all", "day", "night"])
ap.add_argument("--train", required=True)
ap.add_argument("--val", required=True)
ap.add_argument("--init", default="")
ap.add_argument("--out", required=True)
ap.add_argument("--iters", type=int, default=12000)
ap.add_argument("--eval_every", type=int, default=1000)
ap.add_argument("--bs", type=int, default=64)
ap.add_argument("--lr", type=float, default=2e-3)
ap.add_argument("--crop", default="256,320")
ap.add_argument("--neg_keep", type=float, default=0.5)
ap.add_argument("--width", type=float, default=1.0)
ap.add_argument("--hard", type=float, default=0.25, help="share of crops from the mined hard pool")
ap.add_argument("--hard_pool", type=int, default=4000)
ap.add_argument("--fa_w", type=float, default=2.0, help="zoom selection: weight of a false alarm against a hit")
ap.add_argument("--thr", default="0.6,0.7", help="zoom: the agent's report thresholds, day,night")
ap.add_argument("--workers", type=int, default=20)
ap.add_argument("--load_procs", type=int, default=32)
ap.add_argument("--any_inside", action="store_true", help="wide validation counts every thief, inside the fence or not "
                "(rendered frames carry no inside flag: the drone never flew)")
ap.add_argument("--min_area", type=float, default=40.0, help="wide validation: the smallest thief box counted")
args = ap.parse_args()
os.makedirs(args.out, exist_ok=True)
random.seed(0)
np.random.seed(0)
torch.manual_seed(0)
dev = torch.device("cuda" if torch.cuda.is_available() else "cpu")
N_CLS = len(CLASSES)
image = "feed" if args.mode == "wide" else "zoom"
night = None if args.when == "all" else args.when == "night"
THR_DAY, THR_NIGHT = map(float, args.thr.split(","))
CENTRE_SHARE = 0.25


def _load_one(path, keep, seed):
    return load_frames(path, args.feed, image=image, night=night, neg_keep=keep, rng=random.Random(seed))


def load_parallel(pattern, keep):
    files = sorted({f for p in pattern.split(",") for f in glob.glob(p)})
    with Pool(args.load_procs) as pool:
        parts = pool.starmap(_load_one, [(f, keep, i) for i, f in enumerate(files)], chunksize=1)
    return [fr for part in parts for fr in part], len(files)


t_load = time.time()
train, n_train_files = load_parallel(args.train, args.neg_keep)
val, n_val_files = load_parallel(args.val, 1.0)
thief_idx = [i for i, f in enumerate(train) if any(b[0] == 0 for b in f["boxes"])]
other_idx = [i for i, f in enumerate(train) if not any(b[0] == 0 for b in f["boxes"])]
print(f"train {len(train)} frames from {n_train_files} seeds (thief {len(thief_idx)}, other {len(other_idx)}) "
      f"val {len(val)} from {n_val_files} seeds, loaded in {time.time() - t_load:.0f}s on {dev}", flush=True)
CH, CW = map(int, args.crop.split(","))
in_ch = train[0]["img"].shape[2]

# shared between the loader workers and the training loop
hardness = torch.zeros(len(train)).share_memory_()
hard_idx = torch.zeros(args.hard_pool, dtype=torch.long).share_memory_()
hard_n = torch.zeros(1, dtype=torch.long).share_memory_()


def make_targets(boxes, ignore, H, W):
    """Heatmap, size, offset and centre mask at stride 4 for the boxes, and an ignore map over the ignored boxes."""
    h, w = H // STRIDE, W // STRIDE
    hm = np.zeros((N_CLS, h, w), np.float32)
    wh = np.zeros((2, h, w), np.float32)
    off = np.zeros((2, h, w), np.float32)
    mask = np.zeros((h, w), np.float32)
    ign = np.zeros((N_CLS, h, w), np.float32)
    ys, xs = np.mgrid[0:h, 0:w]
    for c, l, t, r, b in boxes:
        bw, bh = r - l, b - t
        if bw < 2 or bh < 2:
            continue
        cx, cy = (l + r) / 2.0 / STRIDE, (t + b) / 2.0 / STRIDE
        ix, iy = int(cx), int(cy)
        if not (0 <= ix < w and 0 <= iy < h):
            continue
        sig = gaussian_radius(bw, bh)
        g = np.exp(-((xs - ix) ** 2 + (ys - iy) ** 2) / (2 * sig * sig))
        hm[c] = np.maximum(hm[c], g)
        wh[:, iy, ix] = (math.log(bw), math.log(bh))
        off[:, iy, ix] = (cx - ix, cy - iy)
        mask[iy, ix] = 1.0
    for c, l, t, r, b in ignore:
        x0, x1 = max(0, int(l // STRIDE)), min(w, int(math.ceil(r / STRIDE)))
        y0, y1 = max(0, int(t // STRIDE)), min(h, int(math.ceil(b / STRIDE)))
        if x1 > x0 and y1 > y0:
            ign[c, y0:y1, x0:x1] = 1.0
    return hm, wh, off, mask, ign


def sample(fr, rng):
    """One augmented crop: centred near a thief 75 % of the time, near another object 10 %, anywhere else 15 %."""
    img = fr["img"].astype(np.float32) / 255.0
    H, W = img.shape[:2]
    boxes = fr["boxes"]
    thieves = [x for x in boxes if x[0] == 0]
    roll = rng.random()
    pick = rng.choice(thieves) if thieves and roll < 0.75 else (rng.choice(boxes) if boxes and roll < 0.85 else None)
    if pick is not None:
        _c, l, t, r, b = pick
        cx, cy = (l + r) / 2 + rng.uniform(-CW / 3, CW / 3), (t + b) / 2 + rng.uniform(-CH / 3, CH / 3)
        x0, y0 = int(np.clip(cx - CW / 2, 0, W - CW)), int(np.clip(cy - CH / 2, 0, H - CH))
    else:
        x0, y0 = rng.randint(0, W - CW), rng.randint(0, H - CH)
    img = img[y0:y0 + CH, x0:x0 + CW]
    bx, ig = [], []
    for c, l, t, r, b in boxes:
        l2, t2, r2, b2 = max(l - x0, 0), max(t - y0, 0), min(r - x0, CW), min(b - y0, CH)
        if r2 - l2 < 2 or b2 - t2 < 2:
            continue
        share = (r2 - l2) * (b2 - t2) / max(1e-6, (r - l) * (b - t))
        if share >= 0.5:
            bx.append((c, l2, t2, r2, b2))
        elif share >= 0.15:
            ig.append((c, l2, t2, r2, b2))
    if rng.random() < 0.5:
        img = img[:, ::-1]
        bx = [(c, CW - r, t, CW - l, b) for c, l, t, r, b in bx]
        ig = [(c, CW - r, t, CW - l, b) for c, l, t, r, b in ig]
    img = np.clip(img, 0, 1) ** rng.uniform(0.7, 1.4)
    img = np.clip(img * rng.uniform(0.85, 1.15) + rng.uniform(-0.08, 0.08), 0, 1)
    if rng.random() < 0.3:
        img = np.clip(img + np.random.normal(0, rng.uniform(0.005, 0.03), img.shape), 0, 1)
    hm, wh, off, mask, ign = make_targets(bx, ig, CH, CW)
    return np.ascontiguousarray(img.transpose(2, 0, 1), dtype=np.float32), hm, wh, off, mask, ign


class Crops(IterableDataset):
    """Endless crops: --hard of them from the mined pool, the rest half from frames that show a thief."""

    def __iter__(self):
        info = torch.utils.data.get_worker_info()
        rng = random.Random(1000 + (info.id if info else 0))
        np.random.seed(2000 + (info.id if info else 0))
        while True:
            n_hard = int(hard_n[0])
            if n_hard > 0 and rng.random() < args.hard:
                i = int(hard_idx[rng.randrange(n_hard)])
            elif thief_idx and (rng.random() < 0.5 or not other_idx):
                i = rng.choice(thief_idx)
            else:
                i = rng.choice(other_idx)
            yield (*sample(train[i], rng), i)


def focal(pred, gt, ign):
    p = torch.sigmoid(pred).clamp(1e-4, 1 - 1e-4)
    pos = gt.eq(1).float()
    neg = (1 - pos) * (1 - ign)
    pl = torch.log(p) * (1 - p) ** 2 * pos
    nl = torch.log(1 - p) * p ** 2 * (1 - gt) ** 4 * neg
    n = pos.sum().clamp(min=1)
    return -(pl.sum() + nl.sum()) / n


def loss_fn(out, hm, wh, off, mask, ign):
    l_hm = focal(out[:, :N_CLS], hm, ign)
    m = mask.unsqueeze(1)
    k = mask.sum().clamp(min=1)
    l_wh = F.l1_loss(out[:, N_CLS:N_CLS + 2] * m, wh * m, reduction="sum") / k
    l_off = F.l1_loss(torch.sigmoid(out[:, N_CLS + 2:]) * m, off * m, reduction="sum") / k
    return l_hm + 0.5 * l_wh + l_off, (l_hm.item(), l_wh.item(), l_off.item())


BASE_THRESH = 0.3 if args.mode == "wide" else 0.1


def outputs(model):
    model.eval()
    dets = []
    with torch.no_grad():
        for i in range(0, len(val), 16):
            x = np.stack([f["img"].astype(np.float32).transpose(2, 0, 1) / 255.0 for f in val[i:i + 16]])
            for out in model(torch.from_numpy(x).to(dev)).float().cpu().numpy():
                dets.append(decode(out, thresh=BASE_THRESH))
    model.train()
    return dets


def thief_boxes(fr):
    return [(l, t, r, b) for (k, _i, l, t, r, b, _in) in fr["labels"] if k == "thief"]


def zoom_eval(all_dets, thr_day, thr_night):
    """The close-up decision as the agent makes it, per frame: hit, false alarm, miss (a centred thief, no report)."""
    st = {k: dict(frames=0, centred=0, hit=0, fa=0, fa_dog=0, fa_none=0, fa_badbox=0, miss=0) for k in ("day", "night")}
    for fr, frame_dets in zip(val, all_dets):
        s = st["night" if fr["night"] else "day"]
        s["frames"] += 1
        H, W = fr["img"].shape[:2]
        thr = thr_night if fr["night"] else thr_day
        near = [d for d in frame_dets if math.hypot((d[2] + d[4]) / 2 - W / 2, (d[3] + d[5]) / 2 - H / 2) < CENTRE_SHARE * W]
        best = max(near, key=lambda d: d[1]) if near else None
        person = max((d for d in near if d[0] == 0), key=lambda d: d[1], default=None)
        report = person is not None and best is not None and best[0] == 0 and person[1] >= thr
        tb = thief_boxes(fr)
        centred = any(math.hypot((l + r) / 2 - W / 2, (t + b) / 2 - H / 2) < CENTRE_SHARE * W and (b - t) >= 12
                      for (l, t, r, b) in tb)
        s["centred"] += int(centred)
        if report:
            if any(iou(person[2:], g) >= 0.5 for g in tb):
                s["hit"] += 1
            else:
                s["fa"] += 1
                if any(iou(person[2:], g) > 0.1 for g in tb):
                    s["fa_badbox"] += 1
                elif any(k == "dog" and iou(person[2:], (l, t, r, b)) > 0.1 for (k, _i, l, t, r, b, _in) in fr["labels"]):
                    s["fa_dog"] += 1
                else:
                    s["fa_none"] += 1
        elif centred:
            s["miss"] += 1
    return st


def wide_eval(all_dets, thresh):
    stats = {k: dict(gt=0, hit=0, fp=0, frames=0) for k in ("day", "night")}
    for fr, frame_dets in zip(val, all_dets):
        s = stats["night" if fr["night"] else "day"]
        s["frames"] += 1
        dets = [d for d in frame_dets if d[0] == 0 and d[1] >= thresh]
        gts = [(l, t, r, b) for (k, _i, l, t, r, b, ins) in fr["labels"]
               if k == "thief" and (ins or args.any_inside) and (r - l) * (b - t) >= args.min_area]
        used = set()
        for g in gts:
            s["gt"] += 1
            best = max(((iou(d[2:], g), j) for j, d in enumerate(dets)), default=(0, -1))
            if best[0] >= 0.5:
                s["hit"] += 1
                used.add(best[1])
        for j, d in enumerate(dets):
            if j not in used and not any(iou(d[2:], g) > 0.1 for g in thief_boxes(fr)):
                s["fp"] += 1
    return {k: dict(v, recall=round(v["hit"] / max(1, v["gt"]), 3)) for k, v in stats.items()}


def score_and_text(outs):
    if args.mode == "zoom":
        lines, sc = [], None
        for td, tn in ((0.5, 0.6), (0.55, 0.65), (THR_DAY, THR_NIGHT), (0.65, 0.75), (0.7, 0.8)):
            m = zoom_eval(outs, td, tn)
            s = sum(v["hit"] for v in m.values()) - args.fa_w * sum(v["fa"] for v in m.values())
            if (td, tn) == (THR_DAY, THR_NIGHT):
                sc = s
            lines.append(f"   thr {td}/{tn}: " + " | ".join(
                f"{k} hit {v['hit']}/{v['centred']} fa {v['fa']} (dog {v['fa_dog']} box {v['fa_badbox']} none {v['fa_none']}) "
                f"miss {v['miss']} of {v['frames']}" for k, v in m.items()) + f"  score {s:.1f}")
        return sc, "\n".join(lines)
    lines, sc = [], None
    for th in (0.3, 0.35, 0.4, 0.5, 0.6):
        m = wide_eval(outs, th)
        s = sum(v["hit"] for v in m.values()) - 0.1 * sum(v["fp"] for v in m.values())
        if th == 0.4:
            sc = s
        lines.append(f"   th {th}: " + " ".join(f"{k} rec {v['recall']} ({v['hit']}/{v['gt']}) fp {v['fp']}/{v['frames']}"
                                           for k, v in m.items()) + f"  score {s:.1f}")
    return sc, "\n".join(lines)


def refresh_hard_pool():
    """The hardest frames seen so far become the pool the next crops draw --hard of their share from."""
    seen = int((hardness > 0).sum())
    k = min(args.hard_pool, seen)
    if k == 0:
        return 0.0
    vals, idx = torch.topk(hardness, k)
    hard_idx[:k] = idx
    hard_n[0] = k
    return float(vals[-1])


model = Net(in_ch=in_ch, w=args.width).to(dev)
if args.init:
    model.load_state_dict(torch.load(args.init, map_location=dev))
opt = torch.optim.AdamW(model.parameters(), lr=args.lr, weight_decay=1e-4)
sched = torch.optim.lr_scheduler.OneCycleLR(opt, max_lr=args.lr, total_steps=args.iters, pct_start=0.05)
history = []
best, text = score_and_text(outputs(model))
torch.save(model.state_dict(), f"{args.out}/best.pt")
print(f"start (init weights) score {best:.1f}\n{text}", flush=True)
history.append(dict(it=0, score=best))

loader = DataLoader(Crops(), batch_size=args.bs, num_workers=args.workers, persistent_workers=True, prefetch_factor=4)
t0, tot = time.time(), np.zeros(3)
for it, (x, hm, wh, off, mask, ign, idx) in enumerate(loader, start=1):
    x, hm, wh, off, mask, ign = (t.to(dev, non_blocking=True) for t in (x, hm, wh, off, mask, ign))
    out = model(x)
    loss, parts = loss_fn(out, hm, wh, off, mask, ign)
    opt.zero_grad()
    loss.backward()
    opt.step()
    sched.step()
    tot += parts
    with torch.no_grad():
        # the strongest person response away from every person (and outside the ignored areas) in each crop
        p = torch.sigmoid(out[:, 0].detach().float())
        away = (hm[:, 0] < 0.1).float() * (1 - ign[:, 0])
        h = (p * away).flatten(1).max(1).values.cpu()
        hardness[idx] = 0.5 * hardness[idx] + 0.5 * h
    if it % args.eval_every == 0 or it == args.iters:
        cut = refresh_hard_pool()
        sc, text = score_and_text(outputs(model))
        msg = (f"it {it} loss {np.round(tot / args.eval_every, 3)} {time.time() - t0:.0f}s  hard pool {int(hard_n[0])} "
               f"(hardness >= {cut:.2f})\n{text}")
        tot[:] = 0
        history.append(dict(it=it, score=sc))
        if sc > best:
            best = sc
            torch.save(model.state_dict(), f"{args.out}/best.pt")
            msg += f"\n   new best {sc:.1f}"
        torch.save(model.state_dict(), f"{args.out}/last.pt")
        print(msg, flush=True)
    if it >= args.iters:
        break

model.load_state_dict(torch.load(f"{args.out}/best.pt", map_location=dev))
model = model.float().cpu().eval()
H, W = val[0]["img"].shape[:2]
torch.onnx.export(model, torch.zeros(1, in_ch, H, W), f"{args.out}/model.onnx", input_names=["x"], output_names=["y"],
                  opset_version=17, dynamo=False)
json.dump(dict(args=vars(args), best=best, history=history), open(f"{args.out}/train_summary.json", "w"), indent=1)
print("exported", f"{args.out}/model.onnx", "best score", best, flush=True)
import multiprocessing
for child in multiprocessing.active_children():
    child.terminate()
os._exit(0)
