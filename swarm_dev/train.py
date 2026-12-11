"""Train the detector on recorded frames and report validation metrics; exports ONNX."""

import argparse
import os
import random
import time

import numpy as np
import torch

from det import CLASSES, Net, decode, iou, load_frames, loss_fn, make_targets

ap = argparse.ArgumentParser()
ap.add_argument("--feed", default="thermal")
ap.add_argument("--epochs", type=int, default=30)
ap.add_argument("--iters", type=int, default=3000)
ap.add_argument("--eval_every", type=int, default=500)
ap.add_argument("--bs", type=int, default=16)
ap.add_argument("--crop", default="256,320")
ap.add_argument("--width", type=float, default=1.0)
ap.add_argument("--out", default="models/thermal")
ap.add_argument("--threads", type=int, default=4)
ap.add_argument("--train", default="data/train/*.pkl.gz")
ap.add_argument("--val", default="data/val/*.pkl.gz")
ap.add_argument("--neg_keep", type=float, default=1.0, help="share of train frames without thief/dog to keep")
ap.add_argument("--init", default="", help="start from these weights")
ap.add_argument("--when", default="all", choices=["all", "day", "night"], help="keep only day or night seeds")
args = ap.parse_args()
torch.set_num_threads(args.threads)
os.makedirs(args.out, exist_ok=True)
random.seed(0)
np.random.seed(0)
torch.manual_seed(0)

night = None if args.when == "all" else args.when == "night"
train = load_frames(args.train, args.feed, night=night, neg_keep=args.neg_keep)
val = load_frames(args.val, args.feed, night=night)
print(f"train frames {len(train)} val frames {len(val)}", flush=True)
CH, CW = map(int, args.crop.split(","))
in_ch = train[0]["img"].shape[2]


def sample(fr):
    img = fr["img"].astype(np.float32) / 255.0
    H, W = img.shape[:2]
    boxes = fr["boxes"]
    thieves = [x for x in boxes if x[0] == 0]
    roll = random.random()
    pick = random.choice(thieves) if thieves and roll < 0.75 else (random.choice(boxes) if boxes and roll < 0.85 else None)
    if pick is not None:
        c, l, t, r, b = pick
        cx, cy = (l + r) / 2 + random.uniform(-CW / 3, CW / 3), (t + b) / 2 + random.uniform(-CH / 3, CH / 3)
        x0, y0 = int(np.clip(cx - CW / 2, 0, W - CW)), int(np.clip(cy - CH / 2, 0, H - CH))
    else:
        x0, y0 = random.randint(0, W - CW), random.randint(0, H - CH)
    img = img[y0:y0 + CH, x0:x0 + CW]
    bx = []
    for c, l, t, r, b in boxes:
        l2, t2, r2, b2 = max(l - x0, 0), max(t - y0, 0), min(r - x0, CW), min(b - y0, CH)
        if r2 - l2 >= 2 and b2 - t2 >= 2 and (r2 - l2) * (b2 - t2) >= 0.5 * (r - l) * (b - t):
            bx.append((c, l2, t2, r2, b2))
    if random.random() < 0.5:
        img = img[:, ::-1]
        bx = [(c, CW - r, t, CW - l, b) for c, l, t, r, b in bx]
    # photometric jitter
    g = random.uniform(0.7, 1.4)
    img = np.clip(img, 0, 1) ** g
    img = np.clip(img * random.uniform(0.85, 1.15) + random.uniform(-0.08, 0.08), 0, 1)
    if random.random() < 0.3:
        img = np.clip(img + np.random.normal(0, random.uniform(0.005, 0.03), img.shape), 0, 1)
    hm, wh, off, mask = make_targets(bx, CH, CW)
    return np.ascontiguousarray(img.transpose(2, 0, 1), dtype=np.float32), hm, wh, off, mask


def batches(frames, bs):
    idx = list(range(len(frames)))
    # weight positive frames a little more
    random.shuffle(idx)
    for i in range(0, len(idx) - bs + 1, bs):
        items = [sample(frames[j]) for j in idx[i:i + bs]]
        yield [torch.from_numpy(np.stack(z)) for z in zip(*items)]


def evaluate(model, frames, thresh=0.3, cache=None):
    """Recall at IoU 0.5 and false positives per day/night; the raw outputs are computed once per call set."""
    model.eval()
    stats = {k: dict(gt=0, hit=0, fp=0, frames=0) for k in ("day", "night")}
    with torch.no_grad():
        for n, fr in enumerate(frames):
            if cache is not None and n in cache:
                out = cache[n]
            else:
                x = torch.from_numpy(fr["img"].astype(np.float32).transpose(2, 0, 1)[None] / 255.0)
                out = model(x)[0].numpy()
                if cache is not None:
                    cache[n] = out
            dets = [d for d in decode(out, thresh=thresh) if d[0] == 0]
            s = stats["night" if fr["night"] else "day"]
            s["frames"] += 1
            gts = [(l, t, r, b) for (k, _i, l, t, r, b, ins) in fr["labels"] if k == "thief" and ins
                   and (r - l) * (b - t) >= 40]
            used = set()
            for g in gts:
                s["gt"] += 1
                best = max(((iou(d[2:], g), j) for j, d in enumerate(dets)), default=(0, -1))
                if best[0] >= 0.5:
                    s["hit"] += 1
                    used.add(best[1])
            for j, d in enumerate(dets):
                if j in used:
                    continue
                if any(iou(d[2:], (l, t, r, b)) > 0.1 for (k, _i, l, t, r, b, _in) in fr["labels"] if k == "thief"):
                    continue
                s["fp"] += 1
    model.train()
    return {k: dict(v, recall=round(v["hit"] / max(1, v["gt"]), 3)) for k, v in stats.items()}


model = Net(in_ch=in_ch, w=args.width)
if args.init:
    model.load_state_dict(torch.load(args.init))
opt = torch.optim.AdamW(model.parameters(), lr=3e-3, weight_decay=1e-4)
sched = torch.optim.lr_scheduler.OneCycleLR(opt, max_lr=3e-3, total_steps=args.iters, pct_start=0.05)
thief_frames = [f for f in train if any(b[0] == 0 for b in f["boxes"])]
other_frames = [f for f in train if not any(b[0] == 0 for b in f["boxes"])]
print("thief frames", len(thief_frames), "other", len(other_frames), flush=True)
best = -1e9
t0, tot = time.time(), np.zeros(3)
for it in range(1, args.iters + 1):
    chosen = [random.choice(thief_frames) if random.random() < 0.5 else random.choice(other_frames) for _ in range(args.bs)]
    x, hm, wh, off, mask = [torch.from_numpy(np.stack(z)) for z in zip(*[sample(f) for f in chosen])]
    out = model(x)
    loss, parts = loss_fn(out, hm, wh, off, mask)
    opt.zero_grad()
    loss.backward()
    opt.step()
    sched.step()
    tot += parts
    if it % args.eval_every == 0 or it == args.iters:
        msg = f"it {it} loss {np.round(tot / args.eval_every, 3)} {time.time() - t0:.0f}s"
        tot[:] = 0
        cache = {}
        for th in (0.2, 0.3, 0.4, 0.5):
            m = evaluate(model, val, thresh=th, cache=cache)
            msg += f"\n   th {th}: " + " ".join(f"{k} rec {v['recall']} ({v['hit']}/{v['gt']}) fp {v['fp']}/{v['frames']}" for k, v in m.items())
            if th == 0.4:
                score = sum(v["hit"] for v in m.values()) - 0.1 * sum(v["fp"] for v in m.values())
        if score > best:
            best = score
            torch.save(model.state_dict(), f"{args.out}/best.pt")
        torch.save(model.state_dict(), f"{args.out}/last.pt")
        print(msg, flush=True)

model.load_state_dict(torch.load(f"{args.out}/best.pt"))
model.eval()
H, W = val[0]["img"].shape[:2] if val else train[0]["img"].shape[:2]
torch.onnx.export(model, torch.zeros(1, in_ch, H, W), f"{args.out}/model.onnx", input_names=["x"], output_names=["y"],
                  opset_version=17, dynamo=False)
print("exported", f"{args.out}/model.onnx")
