"""train_ext.py + --crowd GLOB --crowd_frac P (2026-12-09): a share P of the training crops is drawn from rendered frames of
close pairs of crew men (dbg/an1209/gen_crowd.py), to teach the thermal net to give each man of a touching / overlapping
pair his own box. Everything else is train_ext.py (which is train_gpu2.py's wide-feed training + external frames).

train_ext.py's own notes:
train_gpu2.py's wide-feed training with frames from OUTSIDE the simulator (public thermal datasets) added.

Same model, loss, simulator crops, augmentation and simulator validation as train_gpu2.py; three additions:
  --ext CACHE[,CACHE]   external frame caches made by ext/prep_*.py (list of dict(png, shape, boxes, ignore))
  --ext_frac P          share of training crops drawn from the external frames (1.0 = pre-training on them alone,
                        then --train may be empty; 0.0 = exactly train_gpu2.py)
  --cache FILE          keep the loaded simulator training frames in FILE (loading 50k frames takes 20 minutes)
  --seed N              run-to-run noise: repeat a run with another seed

External crops are rescaled so that the person the crop is centred on is 8-64 px tall (log-uniform), the range the
simulator shows; regions marked "ignore" (unlabelled crowds, riders) give no loss on the person map.

  python train_ext.py --feed thermal --when night --train "" --val "data/c62_val/*.pkl.gz" \
      --ext ext/cache/hituav_train.pkl.gz --ext_frac 1.0 --width 2.5 --iters 6000 --out models/ext_pre_a
"""

import argparse
import glob
import gzip
import json
import math
import os
import pickle
import random
import time
from multiprocessing import Pool

os.environ["DET_PNG"] = "1"

import cv2
import numpy as np
import torch
from torch.utils.data import DataLoader, IterableDataset

from det import CLASSES, STRIDE, Frame, Net, decode, iou, load_frames, loss_fn, make_targets

ap = argparse.ArgumentParser()
ap.add_argument("--feed", default="thermal")
ap.add_argument("--when", default="night", choices=["all", "day", "night"])
ap.add_argument("--train", default="")
ap.add_argument("--val", required=True)
ap.add_argument("--init", default="")
ap.add_argument("--out", required=True)
ap.add_argument("--iters", type=int, default=6000)
ap.add_argument("--eval_every", type=int, default=500)
ap.add_argument("--bs", type=int, default=64)
ap.add_argument("--lr", type=float, default=2e-3)
ap.add_argument("--crop", default="256,320")
ap.add_argument("--neg_keep", type=float, default=0.5)
ap.add_argument("--workers", type=int, default=24)
ap.add_argument("--load_procs", type=int, default=32)
ap.add_argument("--width", type=float, default=1.0)
ap.add_argument("--ext", default="")
ap.add_argument("--ext_val", default="")
ap.add_argument("--ext_frac", type=float, default=0.0)
ap.add_argument("--ext_h", default="8,64")
ap.add_argument("--cache", default="")
ap.add_argument("--crowd", default="")
ap.add_argument("--crowd_frac", type=float, default=0.0)
ap.add_argument("--seed", type=int, default=0)
ap.add_argument("--val_any", type=int, default=0)   # 1: validation counts every labelled thief (frames whose inside flag is unreliable)
ap.add_argument("--dump", type=int, default=0)       # save this many external crops with their targets drawn, and stop
args = ap.parse_args()
os.makedirs(args.out, exist_ok=True)
random.seed(args.seed)
np.random.seed(args.seed)
torch.manual_seed(args.seed)
dev = torch.device("cuda" if torch.cuda.is_available() else "cpu")
night = None if args.when == "all" else args.when == "night"


def _load_one(path, keep, seed):
    return load_frames(path, args.feed, image="feed", night=night, neg_keep=keep, rng=random.Random(seed))


def load_parallel(pattern, keep):
    files = sorted({f for p in pattern.split(",") for f in glob.glob(p)})
    if not files:
        return []
    with Pool(args.load_procs) as pool:
        parts = pool.starmap(_load_one, [(f, keep, i) for i, f in enumerate(files)], chunksize=1)
    return [fr for part in parts for fr in part]


def load_ext(paths):
    out = []
    for p in [q for q in paths.split(",") if q]:
        with gzip.open(p, "rb") as fh:
            d = pickle.load(fh)
        out += [Frame(**x) for x in d["frames"]]
    return out


t_load = time.time()
if args.cache and os.path.exists(args.cache):
    with open(args.cache, "rb") as fh:
        train = pickle.load(fh)
else:
    train = load_parallel(args.train, args.neg_keep) if args.train else []
    if args.cache and train:
        with open(args.cache + ".tmp", "wb") as fh:
            pickle.dump(train, fh, protocol=4)
        os.replace(args.cache + ".tmp", args.cache)
val = load_parallel(args.val, 1.0)
ext = load_ext(args.ext)
crowd = load_parallel(args.crowd, 1.0) if args.crowd else []
crowd = [f for f in crowd if any(b[0] == 0 for b in f["boxes"])]
print(f"crowd frames {len(crowd)}", flush=True)
assert args.crowd_frac == 0.0 or crowd, "--crowd_frac needs --crowd"
ext_val = load_ext(args.ext_val)
thief_frames = [f for f in train if any(b[0] == 0 for b in f["boxes"])]
other_frames = [f for f in train if not any(b[0] == 0 for b in f["boxes"])]
ext_person = [f for f in ext if any(b[0] == 0 for b in f["boxes"])]
ext_other = [f for f in ext if not any(b[0] == 0 for b in f["boxes"])]
print(f"sim train {len(train)} (thief {len(thief_frames)}, other {len(other_frames)}) val {len(val)} | external {len(ext)} "
      f"(person {len(ext_person)}, other {len(ext_other)}) ext val {len(ext_val)} | loaded in {time.time() - t_load:.0f}s on {dev}",
      flush=True)
assert train or ext, "nothing to train on"
assert args.ext_frac == 0.0 or ext, "--ext_frac needs --ext"
assert args.ext_frac == 1.0 or train, "--ext_frac < 1 needs --train"
CH, CW = map(int, args.crop.split(","))
in_ch = val[0]["img"].shape[2]
H_LO, H_HI = map(float, args.ext_h.split(","))


def crop_aug(img, boxes, ignore, rng, edge_ignore=False):
    """train_gpu2.sample from the float image on: crop near an object, flip, tone, noise, targets."""
    H, W = img.shape[:2]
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
    bx = []
    for c, l, t, r, b in boxes:
        l2, t2, r2, b2 = max(l - x0, 0), max(t - y0, 0), min(r - x0, CW), min(b - y0, CH)
        if r2 - l2 >= 2 and b2 - t2 >= 2 and (r2 - l2) * (b2 - t2) >= 0.5 * (r - l) * (b - t):
            bx.append((c, l2, t2, r2, b2))
        elif edge_ignore and c == 0 and r2 > l2 and b2 > t2:
            ignore = ignore + [(l, t, r, b)]          # (external frames) a person cut by the crop edge: neither a target nor background
    ig = [(max(l - x0, 0), max(t - y0, 0), min(r - x0, CW), min(b - y0, CH)) for l, t, r, b in ignore]
    if rng.random() < 0.5:
        img = img[:, ::-1]
        bx = [(c, CW - r, t, CW - l, b) for c, l, t, r, b in bx]
        ig = [(CW - r, t, CW - l, b) for l, t, r, b in ig]
    img = np.clip(img, 0, 1) ** rng.uniform(0.7, 1.4)
    img = np.clip(img * rng.uniform(0.85, 1.15) + rng.uniform(-0.08, 0.08), 0, 1)
    if rng.random() < 0.3:
        img = np.clip(img + np.random.normal(0, rng.uniform(0.005, 0.03), img.shape), 0, 1)
    hm, wh, off, mask = make_targets(bx, CH, CW)
    for l, t, r, b in ig:                              # no loss on the person map there (focal's (1 - gt)^4 weight)
        if r - l >= 1 and b - t >= 1:
            a, c_ = int(l // STRIDE), int(math.ceil(r / STRIDE))
            e, f_ = int(t // STRIDE), int(math.ceil(b / STRIDE))
            hm[0, e:f_, a:c_] = np.where(hm[0, e:f_, a:c_] >= 1.0, 1.0, np.maximum(hm[0, e:f_, a:c_], 0.999))
    return np.ascontiguousarray(img.transpose(2, 0, 1), dtype=np.float32), hm, wh, off, mask


def sample(fr, rng):
    """A simulator frame: exactly train_gpu2.sample."""
    return crop_aug(fr["img"].astype(np.float32) / 255.0, fr["boxes"], [], rng)


def sample_ext(fr, rng):
    """An external frame, rescaled so that one of its people is as tall as the simulator shows them."""
    img = fr["img"]
    boxes, ignore = list(fr["boxes"]), list(fr.get("ignore") or [])
    people = [x for x in boxes if x[0] == 0]
    if people:
        _c, l, t, r, b = rng.choice(people)
        s = math.exp(rng.uniform(math.log(H_LO), math.log(H_HI))) / max(2.0, b - t)
    else:
        s = math.exp(rng.uniform(math.log(0.5), math.log(1.6)))
    H, W = img.shape[:2]
    s = float(np.clip(s, max(0.3, (CH + 2) / H * 0.5, (CW + 2) / W * 0.5), 3.0))
    if abs(s - 1.0) > 0.03:
        img = cv2.resize(img, (max(8, int(round(W * s))), max(8, int(round(H * s)))),
                         interpolation=cv2.INTER_AREA if s < 1 else cv2.INTER_LINEAR)
        img = img.reshape(img.shape[0], img.shape[1], -1)
        boxes = [(c, l * s, t * s, r * s, b * s) for c, l, t, r, b in boxes]
        ignore = [(l * s, t * s, r * s, b * s) for l, t, r, b in ignore]
    H, W = img.shape[:2]
    if H < CH or W < CW:                               # too small after shrinking: mirror the borders outwards
        py, px = max(0, CH - H), max(0, CW - W)
        y0, x0 = rng.randint(0, py), rng.randint(0, px)
        img = cv2.copyMakeBorder(img, y0, py - y0, x0, px - x0, cv2.BORDER_REFLECT_101)
        img = img.reshape(img.shape[0], img.shape[1], -1)
        # mirrored copies of people are unlabelled: the whole border is an ignore region
        ignore = [(l + x0, t + y0, r + x0, b + y0) for l, t, r, b in ignore]
        if y0 > 0: ignore.append((0, 0, img.shape[1], y0))
        if py - y0 > 0: ignore.append((0, y0 + H, img.shape[1], img.shape[0]))
        if x0 > 0: ignore.append((0, 0, x0, img.shape[0]))
        if px - x0 > 0: ignore.append((x0 + W, 0, img.shape[1], img.shape[0]))
        boxes = [(c, l + x0, t + y0, r + x0, b + y0) for c, l, t, r, b in boxes]
    keep = []
    for c, l, t, r, b in boxes:
        if c == 0 and b - t < 5.0:
            ignore.append((l, t, r, b))                # too small to be a target at this scale, and not background either
        else:
            keep.append((c, l, t, r, b))
    return crop_aug(img.astype(np.float32) / 255.0, keep, ignore, rng, edge_ignore=True)


class Crops(IterableDataset):
    """Endless crops: a share from the external frames, the rest as train_gpu2 (half from frames that show a thief)."""

    def __iter__(self):
        info = torch.utils.data.get_worker_info()
        wid = info.id if info else 0
        rng = random.Random(1000 + wid + 7919 * args.seed)
        np.random.seed(2000 + wid + 7919 * args.seed)
        while True:
            if crowd and rng.random() < args.crowd_frac:
                yield sample(rng.choice(crowd), rng)
                continue
            if ext and rng.random() < args.ext_frac:
                pool = ext_person if (ext_person and rng.random() < 0.7) or not ext_other else ext_other
                yield sample_ext(rng.choice(pool), rng)
            else:
                pool = thief_frames if (thief_frames and rng.random() < 0.5) or not other_frames else other_frames
                yield sample(rng.choice(pool), rng)


if args.dump:
    rng = random.Random(5)
    for i in range(args.dump):
        fr = rng.choice(ext_person if i % 4 else (ext_other or ext_person))
        x, hm, wh, off, mask = sample_ext(fr, rng)
        g = np.repeat((x[0] * 255).astype(np.uint8)[:, :, None], 3, axis=2)
        g = cv2.resize(g, (CW * 3, CH * 3), interpolation=cv2.INTER_NEAREST)
        ig = cv2.resize(((hm[0] > 0.99) & (hm[0] < 1.0)).astype(np.uint8), (CW * 3, CH * 3), interpolation=cv2.INTER_NEAREST)
        g[ig > 0] = (0.6 * g[ig > 0] + 0.4 * np.array([255, 0, 255])).astype(np.uint8)
        for iy, ix in zip(*np.nonzero(mask)):
            bw, bh = math.exp(wh[0, iy, ix]), math.exp(wh[1, iy, ix])
            cx, cy = (ix + off[0, iy, ix]) * STRIDE, (iy + off[1, iy, ix]) * STRIDE
            c = int(np.argmax(hm[:, iy, ix]))
            cv2.rectangle(g, (int((cx - bw / 2) * 3), int((cy - bh / 2) * 3)), (int((cx + bw / 2) * 3), int((cy + bh / 2) * 3)),
                          (0, 255, 0) if c == 0 else (0, 160, 255), 1)
        cv2.imwrite(f"{args.out}/dump_{i:02d}.png", g)
    print("dumped", args.dump, "crops to", args.out)
    os._exit(0)


def outputs(model, frames):
    model.eval()
    dets = []
    with torch.no_grad():
        for i in range(0, len(frames), 16):
            x = np.stack([f["img"].astype(np.float32).transpose(2, 0, 1) / 255.0 for f in frames[i:i + 16]])
            for out in model(torch.from_numpy(x).to(dev)).float().cpu().numpy():
                dets.append(decode(out, thresh=0.3))
    model.train()
    return dets


def evaluate(all_dets, thresh):
    stats = {k: dict(gt=0, hit=0, fp=0, badbox=0, frames=0) for k in ("day", "night")}
    for fr, frame_dets in zip(val, all_dets):
        s = stats["night" if fr["night"] else "day"]
        s["frames"] += 1
        dets = [d for d in frame_dets if d[0] == 0 and d[1] >= thresh]
        gts = [(l, t, r, b) for (k, _i, l, t, r, b, ins) in fr["labels"] if k == "thief" and (ins or args.val_any) and (r - l) * (b - t) >= 40]
        used = set()
        for g in gts:
            s["gt"] += 1
            best = max(((iou(d[2:], g), j) for j, d in enumerate(dets)), default=(0, -1))
            if best[0] >= 0.5:
                s["hit"] += 1
                used.add(best[1])
        for j, d in enumerate(dets):
            if j not in used and not any(iou(d[2:], (l, t, r, b)) > 0.1 for (k, _i, l, t, r, b, _in) in fr["labels"] if k == "thief"):
                s["fp"] += 1
    return {k: dict(v, recall=round(v["hit"] / max(1, v["gt"]), 3)) for k, v in stats.items()}


def evaluate_ext(model, thresh=0.4):
    """External validation frames at their own scale (same-size batches only): people >= 8 px tall found with IoU >= 0.5."""
    if not ext_val:
        return None
    gt = hit = fp = 0
    by = {}
    for f in ext_val:
        by.setdefault(tuple(f["shape"]), []).append(f)
    for _shape, frames in by.items():
        for fr, dets in zip(frames, outputs(model, frames)):
            dets = [d for d in dets if d[0] == 0 and d[1] >= thresh]
            people = [x[1:] for x in fr["boxes"] if x[0] == 0]
            ign = people + list(fr.get("ignore") or [])
            used = set()
            for g in people:
                if g[3] - g[1] < 8:
                    continue
                gt += 1
                best = max(((iou(d[2:], g), j) for j, d in enumerate(dets)), default=(0, -1))
                if best[0] >= 0.5:
                    hit += 1
                    used.add(best[1])
            fp += sum(1 for j, d in enumerate(dets) if j not in used and not any(iou(d[2:], g) > 0.1 for g in ign))
    return dict(gt=gt, hit=hit, recall=round(hit / max(1, gt), 3), fp=fp, frames=len(ext_val))


def score_of(m):
    return sum(v["hit"] for v in m.values()) - 0.1 * sum(v["fp"] for v in m.values())


model = Net(in_ch=in_ch, w=args.width).to(dev)
if args.init:
    model.load_state_dict(torch.load(args.init, map_location=dev))
opt = torch.optim.AdamW(model.parameters(), lr=args.lr, weight_decay=1e-4)
sched = torch.optim.lr_scheduler.OneCycleLR(opt, max_lr=args.lr, total_steps=args.iters, pct_start=0.05)
history = []

m0 = evaluate(outputs(model, val), 0.4)
best = score_of(m0)
torch.save(model.state_dict(), f"{args.out}/best.pt")
print(f"start (init weights) th 0.4: {json.dumps(m0)} score {best:.1f} | external {evaluate_ext(model)}", flush=True)
history.append(dict(it=0, score=best, m=m0))

loader = DataLoader(Crops(), batch_size=args.bs, num_workers=args.workers, persistent_workers=True, prefetch_factor=4)
t0, tot = time.time(), np.zeros(3)
for it, (x, hm, wh, off, mask) in enumerate(loader, start=1):
    x, hm, wh, off, mask = (t.to(dev, non_blocking=True) for t in (x, hm, wh, off, mask))
    loss, parts = loss_fn(model(x), hm, wh, off, mask)
    opt.zero_grad()
    loss.backward()
    opt.step()
    sched.step()
    tot += parts
    if it % args.eval_every == 0 or it == args.iters:
        outs = outputs(model, val)
        msg = f"it {it} loss {np.round(tot / args.eval_every, 3)} {time.time() - t0:.0f}s"
        tot[:] = 0
        for th in (0.3, 0.4, 0.5, 0.6, 0.7):
            m = evaluate(outs, th)
            msg += f"\n   th {th}: " + " ".join(f"{k} rec {v['recall']} ({v['hit']}/{v['gt']}) fp {v['fp']}/{v['frames']}" for k, v in m.items())
            if th == 0.4:
                sc = score_of(m)
                history.append(dict(it=it, score=sc, m=m))
        e = evaluate_ext(model)
        if e:
            msg += f"\n   external val th 0.4: {e}"
            history[-1]["ext"] = e
        if sc > best:
            best = sc
            torch.save(model.state_dict(), f"{args.out}/best.pt")
            msg += f"\n   new best {sc:.1f}"
        torch.save(model.state_dict(), f"{args.out}/last.pt")
        print(msg, flush=True)
    if it >= args.iters:
        break

# the LAST weights are exported: with external frames in training the simulator-validation "best" is not the aim of a
# pre-training run, and for simulator runs last and best are compared by the caller (dbg/eval_far_pt.py reads either)
model.load_state_dict(torch.load(f"{args.out}/last.pt", map_location=dev))
model = model.float().cpu().eval()
H, W = val[0]["img"].shape[:2]
torch.onnx.export(model, torch.zeros(1, in_ch, H, W), f"{args.out}/last.onnx", input_names=["x"], output_names=["y"],
                  opset_version=17, dynamo=False)
json.dump(dict(args=vars(args), best=best, history=history), open(f"{args.out}/train_summary.json", "w"), indent=1)
print("exported", f"{args.out}/last.onnx", "best score", best, flush=True)
import multiprocessing
for child in multiprocessing.active_children():
    child.terminate()
os._exit(0)
