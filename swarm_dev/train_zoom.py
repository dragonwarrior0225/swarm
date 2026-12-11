"""Train the zoom detector on recorded zoom frames: does the close-up show a thief at its centre, and where is his box."""

import argparse
import math
import os
import random
import time

import numpy as np
import torch

from det import CLASSES, Net, decode, iou, load_frames, loss_fn, make_targets

ap = argparse.ArgumentParser()
ap.add_argument("--feed", default="colour")
ap.add_argument("--neg_keep", type=float, default=1.0, help="share of zoom frames without thief/dog to keep")
ap.add_argument("--init", default="", help="start from these weights")
ap.add_argument("--val_seeds", default="", help="comma list of seeds held out for validation")
ap.add_argument("--epochs", type=int, default=30)
ap.add_argument("--iters", type=int, default=3000)
ap.add_argument("--eval_every", type=int, default=500)
ap.add_argument("--bs", type=int, default=16)
ap.add_argument("--crop", default="256,320")
ap.add_argument("--scale", default="1,1", help="lo,hi: resize a frame by a random factor in this range ...")
ap.add_argument("--scale_p", type=float, default=0.0, help="... with this probability (big men fit a crop, small men grow)")
ap.add_argument("--prefer", default="", help="frames whose file path holds this text are drawn ...")
ap.add_argument("--prefer_p", type=float, default=0.0, help="... this share of the time (e.g. 6.1 body-only data)")
ap.add_argument("--width", type=float, default=1.0)
ap.add_argument("--out", default="models/thermal")
ap.add_argument("--threads", type=int, default=4)
ap.add_argument("--train", default="data/zoom/*.pkl.gz")
ap.add_argument("--when", default="all", choices=["all", "day", "night"], help="keep only day or night seeds")
args = ap.parse_args()
torch.set_num_threads(args.threads)
os.makedirs(args.out, exist_ok=True)
random.seed(0)
np.random.seed(0)
torch.manual_seed(0)

night = None if args.when == "all" else args.when == "night"
allf = load_frames(args.train, args.feed, image="zoom", night=night, neg_keep=args.neg_keep)
vs = {int(x) for x in args.val_seeds.split(",") if x}
train = [f for f in allf if f["seed"] not in vs]
val = [f for f in allf if f["seed"] in vs]
del allf
print(f"train frames {len(train)} val frames {len(val)}", flush=True)
CH, CW = map(int, args.crop.split(","))
in_ch = train[0]["img"].shape[2]


SC_LO, SC_HI = map(float, args.scale.split(","))


def sample(fr):
    img = fr["img"].astype(np.float32) / 255.0
    H, W = img.shape[:2]
    boxes = fr["boxes"]
    if args.scale_p > 0 and random.random() < args.scale_p:
        import cv2
        s = math.exp(random.uniform(math.log(SC_LO), math.log(SC_HI)))
        nh, nw = max(CH, int(round(H * s))), max(CW, int(round(W * s)))
        sy, sx = nh / H, nw / W
        img = cv2.resize(img, (nw, nh), interpolation=cv2.INTER_LINEAR)
        if img.ndim == 2:
            img = img[:, :, None]
        boxes = [(c, l * sx, t * sy, r * sx, b * sy) for c, l, t, r, b in boxes]
        H, W = nh, nw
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


def centre_target(fr):
    """The thief the zoom was aimed at: one whose box holds a point near the image centre."""
    H, W = fr["img"].shape[:2]
    best = None
    for (k, _i, l, t, r, b, ins) in fr["labels"]:
        if k != "thief" or not ins:
            continue
        cx, cy = (l + r) / 2, (t + b) / 2
        d = math.hypot(cx - W / 2, cy - H / 2)
        if d < 0.25 * W and (best is None or d < best[0]):
            best = (d, (l, t, r, b))
    return None if best is None else best[1]


def confirm(dets, H, W, thresh):
    """The agent's rule: the strongest thief detection near the centre, if it reaches thresh."""
    c = [d for d in dets if d[0] == 0 and d[1] >= thresh
         and math.hypot((d[2] + d[4]) / 2 - W / 2, (d[3] + d[5]) / 2 - H / 2) < 0.25 * W]
    return max(c, key=lambda d: d[1]) if c else None


def evaluate(model, frames, thresh=0.3, cache=None):
    """Per zoom frame: a confirmed thief with IoU >= 0.5 is a hit, a confirmation on a frame without one a false alarm."""
    model.eval()
    stats = {k: dict(gt=0, hit=0, fp=0, badbox=0, frames=0) for k in ("day", "night")}
    with torch.no_grad():
        for n, fr in enumerate(frames):
            if cache is not None and n in cache:
                out = cache[n]
            else:
                x = torch.from_numpy(fr["img"].astype(np.float32).transpose(2, 0, 1)[None] / 255.0)
                out = model(x)[0].numpy()
                if cache is not None:
                    cache[n] = out
            H, W = fr["img"].shape[:2]
            d = confirm(decode(out, thresh=0.1), H, W, thresh)
            g = centre_target(fr)
            s = stats["night" if fr["night"] else "day"]
            s["frames"] += 1
            if g is not None:
                s["gt"] += 1
                if d is not None and iou(d[2:], g) >= 0.5:
                    s["hit"] += 1
                elif d is not None:
                    s["badbox"] += 1
            elif d is not None:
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
pref_thief = [f for f in thief_frames if args.prefer and args.prefer in f.get("src", "")]
pref_other = [f for f in other_frames if args.prefer and args.prefer in f.get("src", "")]
print("preferred thief", len(pref_thief), "other", len(pref_other), flush=True)


def draw(pool, pref):
    return random.choice(pref) if pref and random.random() < args.prefer_p else random.choice(pool)

print("thief frames", len(thief_frames), "other", len(other_frames), flush=True)
best = -1e9
t0, tot = time.time(), np.zeros(3)
for it in range(1, args.iters + 1):
    chosen = [draw(thief_frames, pref_thief) if random.random() < 0.5 else draw(other_frames, pref_other) for _ in range(args.bs)]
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
            msg += f"\n   th {th}: " + " ".join(f"{k} rec {v['recall']} ({v['hit']}/{v['gt']}) badbox {v['badbox']} fp {v['fp']}/{v['frames']}" for k, v in m.items())
            if th == 0.4:
                score = sum(v["hit"] for v in m.values()) - sum(v["fp"] + v["badbox"] for v in m.values())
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
