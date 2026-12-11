"""A stronger look network for telling thieves apart on 7x close-ups (development only).

Same data, crops and supervised contrastive loss with crew mates as the hard negatives as reid62.py, but a residual
network on larger crops (128 x 64 by default, 4 stages to 256 channels, a 128-d unit vector), trained from scratch for
longer, with random erasing (a man half behind a panel) and scale jitter. Kept at its best held-out checkpoint (mean
AUC over day and night of same-man vs crew-mate pairs of one seed, crops at least 12 s apart).

Trained on the 6.1 seeds only, so that the same-man rule can be fitted on the 6.2 seeds it has never seen.

  python reid63.py --train "data/c61b/*.pkl.gz,data/c61c/*.pkl.gz,data/c61d/*.pkl.gz" --val "data/c62_val/*.pkl.gz" \
      --out models/reid_f
"""
import argparse, glob, gzip, json, os, pickle, random, time
from multiprocessing import Pool
import numpy as np
import torch, torch.nn as nn, torch.nn.functional as F
import cv2

ap = argparse.ArgumentParser()
ap.add_argument("--train", required=True); ap.add_argument("--val", required=True); ap.add_argument("--out", required=True)
ap.add_argument("--iters", type=int, default=20000); ap.add_argument("--procs", type=int, default=24)
ap.add_argument("--lr", type=float, default=1e-3)
ap.add_argument("--h", type=int, default=128); ap.add_argument("--w", type=int, default=64)
ap.add_argument("--width", type=int, default=32, help="channels of the first stage; doubled at each of the 4 stages")
ap.add_argument("--dim", type=int, default=128)
ap.add_argument("--P", type=int, default=32); ap.add_argument("--K", type=int, default=4)
ap.add_argument("--eval_every", type=int, default=1000)
ap.add_argument("--init", default="")
ap.add_argument("--when", default="all", choices=["all", "day", "night"])
args = ap.parse_args()
os.makedirs(args.out, exist_ok=True)
H, W = args.h, args.w


def crops(path):
    with gzip.open(path, "rb") as fh:
        d = pickle.load(fh)
    seed, out = d["result"]["seed"], []
    for f in d["frames"]:
        if f["image"] != "zoom":
            continue
        if args.when != "all" and bool(f["night"]) != (args.when == "night"):
            continue
        img = f["img"]
        Hh, Ww = img.shape[:2]
        for (k, ident, l, t, r, b, ins) in f["labels"]:
            if k != "thief" or (b - t) < 40 or (r - l) < 12:
                continue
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


class Block(nn.Module):
    def __init__(self, i, o, s):
        super().__init__()
        self.c1 = nn.Conv2d(i, o, 3, s, 1, bias=False); self.b1 = nn.BatchNorm2d(o)
        self.c2 = nn.Conv2d(o, o, 3, 1, 1, bias=False); self.b2 = nn.BatchNorm2d(o)
        self.sc = None if (i == o and s == 1) else nn.Sequential(nn.Conv2d(i, o, 1, s, bias=False), nn.BatchNorm2d(o))

    def forward(self, x):
        y = F.relu(self.b1(self.c1(x)), inplace=True)
        y = self.b2(self.c2(y))
        return F.relu(y + (x if self.sc is None else self.sc(x)), inplace=True)


class Emb(nn.Module):
    def __init__(self, width=32, dim=128):
        super().__init__()
        c = [width, width * 2, width * 4, width * 8]
        self.stem = nn.Sequential(nn.Conv2d(3, c[0], 3, 2, 1, bias=False), nn.BatchNorm2d(c[0]), nn.ReLU(True))
        self.s1 = nn.Sequential(Block(c[0], c[0], 1), Block(c[0], c[0], 1))
        self.s2 = nn.Sequential(Block(c[0], c[1], 2), Block(c[1], c[1], 1))
        self.s3 = nn.Sequential(Block(c[1], c[2], 2), Block(c[2], c[2], 1))
        self.s4 = nn.Sequential(Block(c[2], c[3], 2), Block(c[3], c[3], 1))
        self.fc = nn.Linear(c[3], dim)
        self.bn = nn.BatchNorm1d(dim)

    def forward(self, x):
        x = self.s4(self.s3(self.s2(self.s1(self.stem(x - 0.5)))))
        x = x.mean(dim=(2, 3))
        return F.normalize(self.bn(self.fc(x)), dim=1)


t0 = time.time()
tr, va = load(args.train), load(args.val)
print(f"crops: train {len(tr)} (night {sum(c[2] for c in tr)}) val {len(va)} in {time.time() - t0:.0f}s", flush=True)
ids = {}
for i, c in enumerate(tr):
    ids.setdefault((c[0], c[1]), []).append(i)
ids = {k: v for k, v in ids.items() if len(v) >= 2}
by_seed = {}
for k in ids:
    by_seed.setdefault(k[0], []).append(k)
keys = list(ids)
print(f"identities {len(keys)} in {len(by_seed)} seeds", flush=True)
dev = torch.device("cuda")
net = Emb(args.width, args.dim).to(dev)
if args.init:
    net.load_state_dict(torch.load(args.init, map_location=dev))
opt = torch.optim.AdamW(net.parameters(), lr=args.lr, weight_decay=5e-4)
sched = torch.optim.lr_scheduler.OneCycleLR(opt, max_lr=args.lr, total_steps=args.iters, pct_start=0.05)
rng = random.Random(0)


def aug(item):
    region, (l, t, r, b) = item[5], item[6]
    bw, bh = r - l, b - t
    j = lambda: rng.uniform(-0.1, 0.1)
    L, T = max(0, int(l + j() * bw)), max(0, int(t + j() * bh))
    R, B = min(region.shape[1], int(r + j() * bw)), min(region.shape[0], int(b + j() * bh))
    c = cv2.resize(region[T:max(B, T + 4), L:max(R, L + 4)], (W, H), interpolation=cv2.INTER_AREA)
    x = c.astype(np.float32) / 255.0
    if rng.random() < 0.5:
        x = x[:, ::-1]
    x = np.clip(x ** rng.uniform(0.75, 1.3) * rng.uniform(0.8, 1.2), 0, 1)
    if rng.random() < 0.3:
        x = np.clip(x + np.random.normal(0, rng.uniform(0.01, 0.04), x.shape), 0, 1)
    if rng.random() < 0.3:
        # random erasing: part of the man hidden, as behind a panel edge or a bush
        eh, ew = int(H * rng.uniform(0.15, 0.45)), int(W * rng.uniform(0.3, 1.0))
        y0, x0 = rng.randint(0, H - eh), rng.randint(0, W - ew)
        x = x.copy()
        x[y0:y0 + eh, x0:x0 + ew] = rng.uniform(0, 1)
    return np.ascontiguousarray(x.transpose(2, 0, 1), dtype=np.float32)


def batch(P, K):
    chosen = []
    while len(chosen) < P:
        k = rng.choice(keys)
        if k in chosen:
            continue
        chosen.append(k)
        mates = [m for m in by_seed[k[0]] if m != k and m not in chosen]
        if mates and len(chosen) < P:
            chosen.append(rng.choice(mates))      # a crew mate: the hard negative that matters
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
    D = np.maximum(0.0, 2.0 - 2.0 * (E @ E.T))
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
            out["night" if night else "day"] = dict(auc=round(float(auc), 4), same=int(len(s)), diff=int(len(dd)),
                                                    mate_below_same95=round(float(np.mean(dd < np.quantile(s, 0.95))), 3))
    return out


best_auc = -1.0
for it in range(1, args.iters + 1):
    x, y = batch(args.P, args.K)
    e = net(x)
    sim = e @ e.t() / 0.1
    n = len(y)
    eye = torch.eye(n, dtype=torch.bool, device=dev)
    sim = sim.masked_fill(eye, -1e9)
    pos = (y[:, None] == y[None, :]) & ~eye
    logp = sim - torch.logsumexp(sim, dim=1, keepdim=True)
    loss = -(logp * pos).sum(1).div(pos.sum(1).clamp(min=1)).mean()
    opt.zero_grad(); loss.backward(); opt.step(); sched.step()
    if it % args.eval_every == 0 or it == args.iters:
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
torch.onnx.export(net, torch.zeros(1, 3, H, W), f"{args.out}/reid.onnx", input_names=["x"], output_names=["e"],
                  opset_version=17, dynamo=False)
json.dump(dict(args=vars(args), best_auc=best_auc), open(f"{args.out}/summary.json", "w"))
print("exported", flush=True)
os._exit(0)
