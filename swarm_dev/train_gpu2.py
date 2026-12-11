"""GPU training for the Sentinel detectors: the same model, loss, crops, augmentation and validation metrics as
train.py (wide feed) and train_zoom.py (close-ups), with parallel data loading and a CUDA device.

  python train_gpu.py --mode wide --feed colour --when day   --train "data/c61b/*.pkl.gz" --val "data/c61b_val/*.pkl.gz" \
      --init models/colour_day_d/best.pt --out models/colour_day_e
  python train_gpu.py --mode wide --feed thermal --when night ... --init models/thermal_c/best.pt --out models/thermal_e
  python train_gpu.py --mode zoom --feed colour ... --init models/zoom_d/best.pt --out models/zoom_e

Frames are held PNG-compressed in memory (DET_PNG=1 is forced) and decoded in the loader workers.
The checkpoint kept is the best validation score at the 0.4 threshold, scored as in the CPU trainers.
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
from torch.utils.data import DataLoader, IterableDataset

from det import Net, decode, iou, load_frames, loss_fn, make_targets

ap = argparse.ArgumentParser()
ap.add_argument("--mode", choices=["wide", "zoom"], required=True)
ap.add_argument("--feed", default="colour")
ap.add_argument("--when", default="all", choices=["all", "day", "night"])
ap.add_argument("--train", required=True)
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
args = ap.parse_args()
os.makedirs(args.out, exist_ok=True)
random.seed(0)
np.random.seed(0)
torch.manual_seed(0)
dev = torch.device("cuda" if torch.cuda.is_available() else "cpu")

image = "feed" if args.mode == "wide" else "zoom"
night = None if args.when == "all" else args.when == "night"


def _load_one(path, keep, seed):
    """One recorded seed's frames, PNG-packed; the negatives kept are drawn reproducibly per file."""
    return load_frames(path, args.feed, image=image, night=night, neg_keep=keep, rng=random.Random(seed))


def load_parallel(pattern, keep):
    """load_frames over many files at once: reading and packing ~75 MB per seed is the slow part."""
    files = sorted({f for p in pattern.split(",") for f in glob.glob(p)})
    with Pool(args.load_procs) as pool:
        parts = pool.starmap(_load_one, [(f, keep, i) for i, f in enumerate(files)], chunksize=1)
    return [fr for part in parts for fr in part]


t_load = time.time()
train = load_parallel(args.train, args.neg_keep)
val = load_parallel(args.val, 1.0)
thief_frames = [f for f in train if any(b[0] == 0 for b in f["boxes"])]
other_frames = [f for f in train if not any(b[0] == 0 for b in f["boxes"])]
print(f"train {len(train)} (thief {len(thief_frames)}, other {len(other_frames)}) val {len(val)} "
      f"loaded in {time.time() - t_load:.0f}s on {dev}", flush=True)
CH, CW = map(int, args.crop.split(","))
in_ch = train[0]["img"].shape[2]


def sample(fr, rng):
    """One augmented crop, as in train.py / train_zoom.py: centred near a thief 75 % of the time."""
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
    bx = []
    for c, l, t, r, b in boxes:
        l2, t2, r2, b2 = max(l - x0, 0), max(t - y0, 0), min(r - x0, CW), min(b - y0, CH)
        if r2 - l2 >= 2 and b2 - t2 >= 2 and (r2 - l2) * (b2 - t2) >= 0.5 * (r - l) * (b - t):
            bx.append((c, l2, t2, r2, b2))
    if rng.random() < 0.5:
        img = img[:, ::-1]
        bx = [(c, CW - r, t, CW - l, b) for c, l, t, r, b in bx]
    img = np.clip(img, 0, 1) ** rng.uniform(0.7, 1.4)
    img = np.clip(img * rng.uniform(0.85, 1.15) + rng.uniform(-0.08, 0.08), 0, 1)
    if rng.random() < 0.3:
        img = np.clip(img + np.random.normal(0, rng.uniform(0.005, 0.03), img.shape), 0, 1)
    hm, wh, off, mask = make_targets(bx, CH, CW)
    return np.ascontiguousarray(img.transpose(2, 0, 1), dtype=np.float32), hm, wh, off, mask


class Crops(IterableDataset):
    """Endless crops, half from frames that show a thief."""

    def __iter__(self):
        info = torch.utils.data.get_worker_info()
        rng = random.Random(1000 + (info.id if info else 0))
        np.random.seed(2000 + (info.id if info else 0))
        while True:
            pool = thief_frames if (thief_frames and rng.random() < 0.5) or not other_frames else other_frames
            yield sample(rng.choice(pool), rng)


def centre_target(fr):
    H, W = fr["img"].shape[:2]
    best = None
    for (k, _i, l, t, r, b, ins) in fr["labels"]:
        if k != "thief" or not ins:
            continue
        d = math.hypot((l + r) / 2 - W / 2, (t + b) / 2 - H / 2)
        if d < 0.25 * W and (best is None or d < best[0]):
            best = (d, (l, t, r, b))
    return None if best is None else best[1]


BASE_THRESH = 0.3 if args.mode == "wide" else 0.1


def outputs(model):
    """Every validation frame's detections, decoded once at the lowest threshold any metric reads. A higher
    threshold keeps the subset scoring at least that much, which is exactly what decode() would return there."""
    model.eval()
    dets = []
    with torch.no_grad():
        for i in range(0, len(val), 16):
            x = np.stack([f["img"].astype(np.float32).transpose(2, 0, 1) / 255.0 for f in val[i:i + 16]])
            for out in model(torch.from_numpy(x).to(dev)).float().cpu().numpy():
                dets.append(decode(out, thresh=BASE_THRESH))
    model.train()
    return dets


def evaluate(all_dets, thresh):
    stats = {k: dict(gt=0, hit=0, fp=0, badbox=0, frames=0) for k in ("day", "night")}
    for fr, frame_dets in zip(val, all_dets):
        s = stats["night" if fr["night"] else "day"]
        s["frames"] += 1
        if args.mode == "wide":
            dets = [d for d in frame_dets if d[0] == 0 and d[1] >= thresh]
            gts = [(l, t, r, b) for (k, _i, l, t, r, b, ins) in fr["labels"] if k == "thief" and ins and (r - l) * (b - t) >= 40]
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
        else:
            H, W = fr["img"].shape[:2]
            cand = [d for d in frame_dets if d[0] == 0 and d[1] >= thresh
                    and math.hypot((d[2] + d[4]) / 2 - W / 2, (d[3] + d[5]) / 2 - H / 2) < 0.25 * W]
            d = max(cand, key=lambda d: d[1]) if cand else None
            g = centre_target(fr)
            if g is not None:
                s["gt"] += 1
                if d is not None and iou(d[2:], g) >= 0.5:
                    s["hit"] += 1
                elif d is not None:
                    s["badbox"] += 1
            elif d is not None:
                s["fp"] += 1
    return {k: dict(v, recall=round(v["hit"] / max(1, v["gt"]), 3)) for k, v in stats.items()}


def score_of(m):
    if args.mode == "wide":
        return sum(v["hit"] for v in m.values()) - 0.1 * sum(v["fp"] for v in m.values())
    return sum(v["hit"] for v in m.values()) - sum(v["fp"] + v["badbox"] for v in m.values())


model = Net(in_ch=in_ch, w=args.width).to(dev)
if args.init:
    model.load_state_dict(torch.load(args.init, map_location=dev))
opt = torch.optim.AdamW(model.parameters(), lr=args.lr, weight_decay=1e-4)
sched = torch.optim.lr_scheduler.OneCycleLR(opt, max_lr=args.lr, total_steps=args.iters, pct_start=0.05)
history = []

m0 = evaluate(outputs(model), 0.4)
best = score_of(m0)
torch.save(model.state_dict(), f"{args.out}/best.pt")
print(f"start (init weights) th 0.4: {json.dumps(m0)} score {best:.1f}", flush=True)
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
        outs = outputs(model)
        msg = f"it {it} loss {np.round(tot / args.eval_every, 3)} {time.time() - t0:.0f}s"
        tot[:] = 0
        for th in (0.3, 0.4, 0.5, 0.6, 0.7):
            m = evaluate(outs, th)
            msg += f"\n   th {th}: " + " ".join(f"{k} rec {v['recall']} ({v['hit']}/{v['gt']}) badbox {v['badbox']} fp {v['fp']}/{v['frames']}" for k, v in m.items())
            if th == 0.4:
                sc = score_of(m)
                history.append(dict(it=it, score=sc, m=m))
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
# os._exit skips the DataLoader's own shutdown: stop its persistent workers first, or they outlive this process
import multiprocessing
for child in multiprocessing.active_children():
    child.terminate()
os._exit(0)
