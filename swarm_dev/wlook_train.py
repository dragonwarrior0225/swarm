"""Wide-frame identity net trained on the agent's OWN boxes (development only).

Data: passive logs of dbg/collect_thlook.py / collect_wlook.py (c40/DIR/SEED.json + SEED.npz): every look is the crop of
one of the agent's tracks in a wide frame (thermal at night: 64x64 grey; colour by day: 64x64x3), with the true man
under the box.  A small residual net, supervised contrastive loss, crew mates as hard negatives.
Cross-fitting: seeds are split in FOLDS by crc32; fold f's model trains on the other folds, so every seed can be
embedded by a model that never saw it (--embed writes SEED.<tag>.npy next to the logs, used by the offline replay).
  python wlook_train.py --dirs c40/thl_v100 --kind thermal --tag wt16 --width 16 [--folds 2] [--iters 6000] [--embed 1]"""
import argparse, glob, json, os, random, time, zlib
import numpy as np
import torch, torch.nn as nn, torch.nn.functional as F
import cv2

ap = argparse.ArgumentParser()
ap.add_argument("--dirs", required=True); ap.add_argument("--kind", default="thermal"); ap.add_argument("--tag", required=True)
ap.add_argument("--width", type=int, default=16); ap.add_argument("--depth", type=int, default=2); ap.add_argument("--dim", type=int, default=64)
ap.add_argument("--folds", type=int, default=2); ap.add_argument("--iters", type=int, default=6000); ap.add_argument("--lr", type=float, default=1e-3)
ap.add_argument("--P", type=int, default=48); ap.add_argument("--K", type=int, default=4)
ap.add_argument("--min_px", type=float, default=20); ap.add_argument("--min_iou", type=float, default=0.5)
ap.add_argument("--embed", type=int, default=1); ap.add_argument("--only_fold", type=int, default=-1)
ap.add_argument("--eval_every", type=int, default=2000)
args = ap.parse_args()
ROOT = "/root/swarm_dev"
OUT = f"{ROOT}/models/wl_{args.tag}"
os.makedirs(OUT, exist_ok=True)
S = 64
CH = 1 if args.kind == "thermal" else 3
LK, CK = ("tlooks", "crops") if args.kind == "thermal" else ("clooks", "ccrops")
GAP_N = 200
t0 = time.time()

files = sorted(f for d in args.dirs.split(",") for f in glob.glob(f"{ROOT}/{d}/*.json"))
X, seed_i, who, trk, nn_, size, iou, fold = [], [], [], [], [], [], [], []
seeds, spans = [], []
for f in files:
    try:
        r = json.load(open(f)); z = np.load(f[:-5] + ".npz")[CK]
    except Exception:
        continue
    L = r.get(LK) or []
    if len(z) != len(L):
        continue
    si = len(seeds); seeds.append(f); spans.append((len(X), len(X) + len(L)))
    fo = zlib.crc32(str(r["seed"]).encode()) % args.folds
    for row, c in zip(L, z):
        X.append(c); seed_i.append(si); trk.append(row[0]); nn_.append(row[2]); size.append(max(row[3], row[4]))
        who.append(row[7] if (row[6] == "thief" and row[8] >= args.min_iou) else -1); iou.append(row[8]); fold.append(fo)
X = np.stack(X) if X else np.zeros((0, S, S), np.uint8)
seed_i, who, trk, nn_, size, fold = map(np.array, (seed_i, who, trk, nn_, size, fold))
print(f"{len(seeds)} seeds, {len(X)} looks ({(who >= 0).sum()} on a thief with IoU >= {args.min_iou}), kind {args.kind}, loaded in {time.time() - t0:.0f}s", flush=True)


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
    def __init__(self, w, d, dim, ch):
        super().__init__()
        c = [w, w * 2, w * 4, w * 8]
        self.stem = nn.Sequential(nn.Conv2d(ch, c[0], 3, 1, 1, bias=False), nn.BatchNorm2d(c[0]), nn.ReLU(True))
        self.s1 = nn.Sequential(Block(c[0], c[0], 2), *[Block(c[0], c[0], 1) for _ in range(d - 1)])
        self.s2 = nn.Sequential(Block(c[0], c[1], 2), *[Block(c[1], c[1], 1) for _ in range(d - 1)])
        self.s3 = nn.Sequential(Block(c[1], c[2], 2), *[Block(c[2], c[2], 1) for _ in range(d - 1)])
        self.s4 = nn.Sequential(Block(c[2], c[3], 2), *[Block(c[3], c[3], 1) for _ in range(d - 1)])
        self.fc = nn.Linear(c[3], dim); self.bn = nn.BatchNorm1d(dim)

    def forward(self, x):
        f = self.s4(self.s3(self.s2(self.s1(self.stem(x - 0.5))))).mean(dim=(2, 3))
        return F.normalize(self.bn(self.fc(f)), dim=1)


dev = torch.device("cuda")


def to_t(x):
    """uint8 crops (N, S, S) or (N, S, S, 3) -> float tensor (N, CH, S, S) in [0, 1]."""
    x = torch.from_numpy(np.ascontiguousarray(x)).float() / 255.0
    return x[:, None] if CH == 1 else x.permute(0, 3, 1, 2)


def embed(net, idx):
    net.eval(); out = []
    with torch.no_grad():
        for i in range(0, len(idx), 2048):
            out.append(net(to_t(X[idx[i:i + 2048]]).to(dev)).cpu().numpy())
    net.train()
    return np.concatenate(out) if out else np.zeros((0, args.dim), np.float32)


def auc_of(a, b):
    a, b = np.asarray(a, float), np.asarray(b, float)
    if not len(a) or not len(b):
        return float("nan")
    allv = np.concatenate([a, b]); rk = allv.argsort().argsort()
    return float((rk[len(a):].sum() - len(b) * (len(b) - 1) / 2) / (len(a) * len(b)))


def evaluate(net, vi):
    """Held-out seeds: crop level (same man >= 20 s apart vs another man of the seed) and track level (track prototypes
    of up to n looks, tracks >= 20 s apart)."""
    vi = vi[who[vi] >= 0]
    E = embed(net, vi)
    out = {}
    same, mate = [], []
    ts = {1: [], 3: [], 8: []}; tm = {1: [], 3: [], 8: []}
    r2 = random.Random(1)
    for si in np.unique(seed_i[vi]):
        loc = np.flatnonzero(seed_i[vi] == si)
        if len(loc) > 500:
            loc = np.sort(np.array(r2.sample(list(loc), 500)))
        e, w, n, t = E[loc], who[vi][loc], nn_[vi][loc], trk[vi][loc]
        D = np.maximum(0.0, 2.0 - 2.0 * (e @ e.T)); iu = np.triu_indices(len(loc), 1)
        sm = w[iu[0]] == w[iu[1]]; far = np.abs(n[iu[0]] - n[iu[1]]) >= GAP_N
        same.append(D[iu][sm & far]); mate.append(D[iu][~sm])
        tracks = []
        for tk in np.unique(t):
            jx = np.flatnonzero(t == tk)
            wj = np.bincount(w[jx]).argmax(); jx = jx[w[jx] == wj]; jx = jx[np.argsort(n[jx])]
            tracks.append((wj, jx, n[jx].min(), n[jx].max()))
        for a in range(len(tracks)):
            for b in range(a + 1, len(tracks)):
                A, B = tracks[a], tracks[b]
                if not (A[2] - B[3] >= GAP_N or B[2] - A[3] >= GAP_N):
                    continue
                for cap in ts:
                    if cap > 1 and min(len(A[1]), len(B[1])) < 2:
                        continue
                    pa, pb = e[A[1][:cap]].mean(0), e[B[1][:cap]].mean(0)
                    d = 2.0 - 2.0 * float(pa @ pb) / max(1e-9, float(np.linalg.norm(pa) * np.linalg.norm(pb)))
                    (ts if A[0] == B[0] else tm)[cap].append(d)
    same, mate = np.concatenate(same), np.concatenate(mate)
    out["crop_auc"] = round(auc_of(same, mate), 4); out["n"] = [len(same), len(mate)]
    for cap in ts:
        a, b = np.array(ts[cap]), np.array(tm[cap])
        if len(a) > 10 and len(b) > 10:
            out[f"track{cap}"] = [round(auc_of(a, b), 4), round(float(np.mean(b < np.quantile(a, 0.9))), 3), len(a), len(b)]
    return out


rng = random.Random(0)


def aug(i):
    x = X[i]
    if rng.random() < 0.6:                      # box jitter
        p = 8
        pad = cv2.copyMakeBorder(x, p, p, p, p, cv2.BORDER_REPLICATE)
        d = [int(rng.uniform(-0.08, 0.08) * S) for _ in range(4)]
        x = cv2.resize(pad[p + d[0]:p + S - d[1], p + d[2]:p + S - d[3]], (S, S), interpolation=cv2.INTER_LINEAR)
    if rng.random() < 0.3:                      # a far man: few pixels
        s = rng.uniform(0.45, 0.85)
        x = cv2.resize(cv2.resize(x, (int(S * s), int(S * s)), interpolation=cv2.INTER_AREA), (S, S), interpolation=cv2.INTER_LINEAR)
    x = x.astype(np.float32) / 255.0
    if rng.random() < 0.5:
        x = x[:, ::-1]
    g = rng.uniform(0.97, 1.03) if CH == 1 else rng.uniform(0.92, 1.08)
    o = rng.uniform(-0.015, 0.015) if CH == 1 else rng.uniform(-0.03, 0.03)
    x = np.clip(x * g + o, 0, 1)
    if rng.random() < 0.3:
        x = np.clip(x + np.random.normal(0, rng.uniform(0.004, 0.015), x.shape), 0, 1)
    x = np.ascontiguousarray(x, dtype=np.float32)
    return x[None] if CH == 1 else x.transpose(2, 0, 1)


def train(fold_id):
    tr = np.flatnonzero((fold != fold_id) & (who >= 0) & (size >= args.min_px)) if args.folds > 1 else np.flatnonzero((who >= 0) & (size >= args.min_px))
    va = np.flatnonzero((fold == fold_id) & (size >= args.min_px)) if args.folds > 1 else tr[: 20000]
    ids = {}
    for i in tr:
        ids.setdefault((int(seed_i[i]), int(who[i])), []).append(i)
    ids = {k: v for k, v in ids.items() if len(v) >= 2}
    by_seed = {}
    for k in ids:
        by_seed.setdefault(k[0], []).append(k)
    keys = list(ids)
    print(f"fold {fold_id}: train looks {len(tr)}, identities {len(keys)} in {len(by_seed)} seeds; held-out looks {len(va)}", flush=True)
    net = Emb(args.width, args.depth, args.dim, CH).to(dev)
    opt = torch.optim.AdamW(net.parameters(), lr=args.lr, weight_decay=5e-4)
    sched = torch.optim.lr_scheduler.OneCycleLR(opt, max_lr=args.lr, total_steps=args.iters, pct_start=0.05)
    for it in range(1, args.iters + 1):
        chosen = []
        while len(chosen) < args.P:
            k = rng.choice(keys)
            if k in chosen:
                continue
            chosen.append(k)
            mates = [m for m in by_seed[k[0]] if m != k and m not in chosen]
            rng.shuffle(mates)
            for m in mates[:3]:
                if len(chosen) < args.P:
                    chosen.append(m)
        xs, ys = [], []
        for j, k in enumerate(chosen[:args.P]):
            v = ids[k]
            for i in (rng.sample(v, args.K) if len(v) >= args.K else [rng.choice(v) for _ in range(args.K)]):
                xs.append(aug(i)); ys.append(j)
        x = torch.from_numpy(np.stack(xs)).to(dev); y = torch.tensor(ys, device=dev)
        e = net(x)
        sim = e @ e.t() / 0.1
        eye = torch.eye(len(y), dtype=torch.bool, device=dev)
        sim = sim.masked_fill(eye, -1e9)
        pos = (y[:, None] == y[None, :]) & ~eye
        logp = sim - torch.logsumexp(sim, dim=1, keepdim=True)
        loss = -(logp * pos).sum(1).div(pos.sum(1).clamp(min=1)).mean()
        opt.zero_grad(); loss.backward(); opt.step(); sched.step()
        if it % args.eval_every == 0 or it == args.iters:
            print(f"  fold {fold_id} it {it} loss {loss.item():.3f} {time.time() - t0:.0f}s held-out {json.dumps(evaluate(net, va))}", flush=True)
    torch.save(net.state_dict(), f"{OUT}/fold{fold_id}.pt")
    m = net.cpu().eval()
    torch.onnx.export(m, torch.zeros(1, CH, S, S), f"{OUT}/fold{fold_id}.onnx", input_names=["x"], output_names=["e"], opset_version=17, dynamo=False)
    print(f"  fold {fold_id}: onnx {os.path.getsize(f'{OUT}/fold{fold_id}.onnx')} bytes", flush=True)
    return net.to(dev)


for f_id in range(args.folds):
    if args.only_fold >= 0 and f_id != args.only_fold:
        continue
    net = train(f_id)
    if args.embed:
        for si, fpath in enumerate(seeds):
            a, b = spans[si]
            if b > a and (args.folds == 1 or fold[a] == f_id):
                np.save(fpath[:-5] + f".{args.tag}.npy", embed(net, np.arange(a, b)))
json.dump(vars(args), open(f"{OUT}/args.json", "w"))
print("done", time.time() - t0, flush=True)
os._exit(0)
