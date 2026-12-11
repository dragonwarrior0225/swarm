"""The look network for telling thieves apart on 7x close-ups (model_reid.onnx), trained on every recorded seed.

As reid.py (the same network, crops and supervised contrastive loss with crew mates as the hard negatives), but kept
at its best held-out checkpoint: the mean over day and night of the AUC between same-man pairs and crew-mate pairs
of one seed, crops at least 12 s apart. Also prints the squared distances at which 2 % / 5 % of crew-mate pairs
pass as the same man and 2 % / 5 % of same-man pairs pass as different, the agent's thresholds.

  python reid62.py --train "data/c61b/*.pkl.gz,...,data/c62/*.pkl.gz" --val "data/c62_val/*.pkl.gz" --out models/reid_d
"""
import argparse, glob, gzip, json, os, pickle, random, time
from multiprocessing import Pool
import numpy as np
import torch, torch.nn as nn, torch.nn.functional as F
import cv2

ap = argparse.ArgumentParser()
ap.add_argument("--train", required=True); ap.add_argument("--val", required=True); ap.add_argument("--out", required=True)
ap.add_argument("--iters", type=int, default=8000); ap.add_argument("--procs", type=int, default=24)
ap.add_argument("--init", default="")
ap.add_argument("--lr", type=float, default=1e-3)
args = ap.parse_args()
os.makedirs(args.out, exist_ok=True)
H, W = 96, 48


def crops(path):
    with gzip.open(path, "rb") as fh:
        d = pickle.load(fh)
    seed, out = d["result"]["seed"], []
    for f in d["frames"]:
        if f["image"] != "zoom":
            continue
        img = f["img"]
        Hh, Ww = img.shape[:2]
        for (k, ident, l, t, r, b, ins) in f["labels"]:
            if k != "thief" or (b - t) < 40 or (r - l) < 12:
                continue
            # keep the box with a margin around it, so training can crop it again a little off, as the zoom net boxes it
            bw, bh = r - l, b - t
            L, T, R, B = max(0, int(l - 0.15 * bw)), max(0, int(t - 0.15 * bh)), min(Ww, int(r + 0.15 * bw)), min(Hh, int(b + 0.15 * bh))
            region = np.ascontiguousarray(img[T:B, L:R])
            box = (l - L, t - T, r - L, b - T)
            c = cv2.resize(region[int(box[1]):int(box[3]), int(box[0]):int(box[2])], (W, H), interpolation=cv2.INTER_AREA)
            out.append((seed, int(ident), bool(f["night"]), int(f["step"]), c, region, box))
    return out


def load(pattern):
    files = sorted({f for p in pattern.split(",") for f in glob.glob(p)})
    with Pool(args.procs) as pool:
        parts = pool.map(crops, files, chunksize=1)
    return [c for p in parts for c in p]


class Emb(nn.Module):
    def __init__(self):
        super().__init__()
        def blk(i, o): return nn.Sequential(nn.Conv2d(i, o, 3, padding=1, bias=False), nn.BatchNorm2d(o), nn.ReLU(True),
                                            nn.Conv2d(o, o, 3, padding=1, bias=False), nn.BatchNorm2d(o), nn.ReLU(True), nn.MaxPool2d(2))
        self.f = nn.Sequential(blk(3, 24), blk(24, 48), blk(48, 64), blk(64, 96))   # 96x48 -> 6x3
        self.fc = nn.Linear(96 * 6 * 3, 64)

    def forward(self, x):
        return F.normalize(self.fc(self.f(x - 0.5).flatten(1)), dim=1)


t0 = time.time()
tr, va = load(args.train), load(args.val)
print(f"crops: train {len(tr)} val {len(va)} in {time.time() - t0:.0f}s", flush=True)
ids = {}
for i, c in enumerate(tr):
    ids.setdefault((c[0], c[1]), []).append(i)
ids = {k: v for k, v in ids.items() if len(v) >= 2}
by_seed = {}
for k in ids:
    by_seed.setdefault(k[0], []).append(k)
keys = list(ids)
dev = torch.device("cuda")
net = Emb().to(dev)
if args.init:
    net.load_state_dict(torch.load(args.init, map_location=dev))
opt = torch.optim.AdamW(net.parameters(), lr=args.lr, weight_decay=1e-4)
sched = torch.optim.lr_scheduler.OneCycleLR(opt, max_lr=args.lr, total_steps=args.iters, pct_start=0.05)
rng = random.Random(0)


def aug(item):
    region, (l, t, r, b) = item[5], item[6]
    bw, bh = r - l, b - t
    j = lambda: rng.uniform(-0.08, 0.08)
    L, T = max(0, int(l + j() * bw)), max(0, int(t + j() * bh))
    R, B = min(region.shape[1], int(r + j() * bw)), min(region.shape[0], int(b + j() * bh))
    c = cv2.resize(region[T:max(B, T + 4), L:max(R, L + 4)], (W, H), interpolation=cv2.INTER_AREA)
    x = c.astype(np.float32) / 255.0
    if rng.random() < 0.5: x = x[:, ::-1]
    x = np.clip(x ** rng.uniform(0.8, 1.25) * rng.uniform(0.85, 1.15), 0, 1)
    dy, dx = rng.randint(-6, 6), rng.randint(-4, 4)
    x = np.roll(x, (dy, dx), (0, 1))
    return np.ascontiguousarray(x.transpose(2, 0, 1))


def batch(P=24, K=4):
    chosen = []
    while len(chosen) < P:
        k = rng.choice(keys)
        mates = [m for m in by_seed[k[0]] if m != k and m not in chosen]
        chosen.append(k)
        if mates and len(chosen) < P:
            chosen.append(rng.choice(mates))     # a crew mate: the hard negative that matters
    xs, ys = [], []
    for j, k in enumerate(chosen[:P]):
        for i in rng.sample(ids[k], min(K, len(ids[k]))):
            xs.append(aug(tr[i])); ys.append(j)
    return torch.from_numpy(np.stack(xs)).to(dev), torch.tensor(ys, device=dev)


def evaluate():
    net.eval()
    with torch.no_grad():
        X = torch.from_numpy(np.stack([c[4].astype(np.float32).transpose(2, 0, 1) / 255.0 for c in va])).to(dev)
        E = torch.cat([net(X[i:i + 512]) for i in range(0, len(X), 512)]).cpu().numpy()
    net.train()
    seed = np.array([hash(c[0]) for c in va]); man = np.array([c[1] for c in va])
    nightv = np.array([c[2] for c in va]); step = np.array([c[3] for c in va])
    D = np.maximum(0.0, 2.0 - 2.0 * (E @ E.T))          # squared distance of unit vectors
    iu = np.triu_indices(len(va), 1)
    ok = (seed[iu[0]] == seed[iu[1]]) & (np.abs(step[iu[0]] - step[iu[1]]) >= 120)
    out = {}
    for night in (False, True):
        m = ok & (nightv[iu[0]] == night) & (nightv[iu[1]] == night)
        d = D[iu][m]
        same = (man[iu[0]] == man[iu[1]])[m]
        s, dd = d[same], d[~same]
        if len(s) and len(dd):
            allv = np.concatenate([s, dd]); rk = allv.argsort().argsort()
            auc = (rk[len(s):].sum() - len(dd) * (len(dd) - 1) / 2) / (len(s) * len(dd))
            t95 = np.quantile(s, 0.95)
            out["night" if night else "day"] = dict(auc=round(float(auc), 3), same=int(len(s)), diff=int(len(dd)),
                                                    diff_above_same95=round(float(np.mean(dd > t95)), 3),
                                                    same_at_mate2=round(float(np.quantile(dd, 0.02)), 3),
                                                    same_at_mate5=round(float(np.quantile(dd, 0.05)), 3),
                                                    diff_at_same98=round(float(np.quantile(s, 0.98)), 3),
                                                    diff_at_same95=round(float(t95), 3))
    return out


best_auc = -1.0
for it in range(1, args.iters + 1):
    x, y = batch()
    e = net(x)
    # supervised contrastive loss: every other crop of the same man is a positive, everyone else in the batch (crew
    # mates included) a negative; unlike a batch-hard triplet it does not collapse to one point at the start
    sim = e @ e.t() / 0.1
    n = len(y)
    eye = torch.eye(n, dtype=torch.bool, device=dev)
    sim = sim.masked_fill(eye, -1e9)
    pos = (y[:, None] == y[None, :]) & ~eye
    logp = sim - torch.logsumexp(sim, dim=1, keepdim=True)
    loss = -(logp * pos).sum(1).div(pos.sum(1).clamp(min=1)).mean()
    opt.zero_grad(); loss.backward(); opt.step(); sched.step()
    if it % 500 == 0 or it == args.iters:
        ev = evaluate()
        auc = float(np.mean([v["auc"] for v in ev.values()])) if ev else 0.0
        mark = ""
        if auc > best_auc:
            best_auc = auc
            torch.save(net.state_dict(), f"{args.out}/reid.pt")
            mark = "  new best"
        print(f"it {it} loss {loss.item():.3f} {time.time() - t0:.0f}s  val {json.dumps(ev)}{mark}", flush=True)
net.load_state_dict(torch.load(f"{args.out}/reid.pt", map_location=dev))
net = net.cpu().eval()
torch.onnx.export(net, torch.zeros(1, 3, H, W), f"{args.out}/reid.onnx", input_names=["x"], output_names=["e"], opset_version=17, dynamo=False)
print("exported", flush=True)
os._exit(0)
