"""The look network retrained on the agent's own close-ups (development only).

The crops come from dbg/collect_crops.py: v45's 7x close-ups as the agent takes them (far and oblique as often as
near), boxed by the zoom network, each with the man's identity and how he is dressed. The network is reid63's
residual net, started from reid_f, trained with the supervised contrastive loss (crew mates as the hard negatives)
plus heads that name his garments, their colours and his build: what tells two men apart, learnt on its own.
Validated on the close-ups of seeds it never saw: same man vs crew mate, at least 3 s apart.

  python reid70.py --crops "crops/tr/*.npz" --init models/reid_f/reid.pt --out models/reid_h [--old "data/c61b/*.pkl.gz"]
"""
import argparse, glob, json, os, random, time, zlib
import numpy as np
import torch, torch.nn as nn, torch.nn.functional as F
import cv2

ap = argparse.ArgumentParser()
ap.add_argument("--crops", required=True); ap.add_argument("--out", required=True); ap.add_argument("--init", default="")
ap.add_argument("--iters", type=int, default=6000); ap.add_argument("--lr", type=float, default=3e-4)
ap.add_argument("--P", type=int, default=32); ap.add_argument("--K", type=int, default=4)
ap.add_argument("--attr_w", type=float, default=0.3); ap.add_argument("--eval_every", type=int, default=500)
ap.add_argument("--real_share", type=float, default=0.0, help="share of a batch's identities drawn from real patrol close-ups (src != gen)")
ap.add_argument("--init_full", default="")
ap.add_argument("--width", type=int, default=32); ap.add_argument("--depth", type=int, default=2)
ap.add_argument("--val_mod", type=int, default=7); ap.add_argument("--val_crops", default=""); ap.add_argument("--min_h", type=float, default=0.0)
args = ap.parse_args()
os.makedirs(args.out, exist_ok=True)
H, W = 128, 64
ATTRS = {"top": ["hoodie", "hoodie_up", "work_jacket", "puffer", "tshirt"], "top_c": list(range(7)),
         "bottom": ["work_trousers", "jeans", "cargo"], "bottom_c": list(range(4)), "back": ["", "backpack", "coil"],
         "head": ["", "beanie", "cap", "hair_short"], "mask": ["", "balaclava", "balaclava3", "gaiter"],
         "build": ["standard", "tall", "heavy", "stocky", "tall_heavy", "slim"], "gloves": [0, 1], "cutters": [0, 1]}

t0 = time.time()
X, meta, is_val = [], [], []
def _load(pattern, flag):
    files = sorted({f for p in pattern.split(",") for f in glob.glob(p)})
    for f in files:
        try:
            d = np.load(f)
            m = json.loads(str(d["meta"]))
        except Exception:
            continue
        if not len(m):
            continue
        c = d["crops"]
        if c.shape[1] != H:
            c = np.stack([cv2.resize(x, (W, H), interpolation=cv2.INTER_AREA) for x in c])
        X.append(c); meta.extend(m); is_val.extend([flag] * len(m))
_load(args.crops, None)
if args.val_crops:
    _load(args.val_crops, True)
X = np.concatenate(X)
seed = np.array([m["seed"] for m in meta], dtype=object)
if args.val_crops:
    val = np.array([v is True for v in is_val])
else:
    val = np.array([zlib.crc32(str(s).encode()) % args.val_mod == 0 for s in seed])
night = np.array([m["night"] for m in meta]); step = np.array([m["step"] for m in meta])
man = np.array([m["man"] for m in meta])
boxh = np.array([m["box"][3] - m["box"][1] for m in meta])
lab = {}
for a, vals in ATTRS.items():
    lab[a] = np.array([vals.index(m["attrs"][a]) if m["attrs"][a] in vals else -100 for m in meta])
print(f"crops {len(X)} (val {val.sum()}, night {night.sum()}) from {len(set(seed))} seeds in {time.time() - t0:.0f}s", flush=True)
tr_idx = np.flatnonzero(~val & (boxh >= args.min_h))
ids = {}
for i in tr_idx:
    ids.setdefault((seed[i], man[i]), []).append(i)
ids = {k: v for k, v in ids.items() if len(v) >= 2}
by_seed = {}
for k in ids:
    by_seed.setdefault(k[0], []).append(k)
keys = list(ids)
src_real = {k: any(meta[i].get("src") != "gen" for i in v) for k, v in ids.items()}
real_keys = [k for k in keys if src_real[k]]
print(f"train identities {len(keys)} in {len(by_seed)} seeds ({len(real_keys)} from real patrols)", flush=True)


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
    def __init__(self, width=None, dim=128, depth=None):
        super().__init__()
        width, depth = width or args.width, depth or args.depth
        c = [width, width * 2, width * 4, width * 8]
        self.stem = nn.Sequential(nn.Conv2d(3, c[0], 3, 2, 1, bias=False), nn.BatchNorm2d(c[0]), nn.ReLU(True))
        self.s1 = nn.Sequential(Block(c[0], c[0], 1), *[Block(c[0], c[0], 1) for _ in range(depth - 1)])
        self.s2 = nn.Sequential(Block(c[0], c[1], 2), *[Block(c[1], c[1], 1) for _ in range(depth - 1)])
        self.s3 = nn.Sequential(Block(c[1], c[2], 2), *[Block(c[2], c[2], 1) for _ in range(depth - 1)])
        self.s4 = nn.Sequential(Block(c[2], c[3], 2), *[Block(c[3], c[3], 1) for _ in range(depth - 1)])
        self.fc = nn.Linear(c[3], dim)
        self.bn = nn.BatchNorm1d(dim)

    def feat(self, x):
        return self.s4(self.s3(self.s2(self.s1(self.stem(x - 0.5))))).mean(dim=(2, 3))

    def forward(self, x):
        return F.normalize(self.bn(self.fc(self.feat(x))), dim=1)


class Net(nn.Module):
    def __init__(self):
        super().__init__()
        self.emb = Emb()
        self.heads = nn.ModuleDict({a: nn.Linear(args.width * 8, len(v)) for a, v in ATTRS.items()})

    def forward(self, x):
        f = self.emb.feat(x)
        e = F.normalize(self.emb.bn(self.emb.fc(f)), dim=1)
        return e, {a: h(f) for a, h in self.heads.items()}


dev = torch.device("cuda")
net = Net().to(dev)
if args.init:
    net.emb.load_state_dict(torch.load(args.init, map_location=dev))
if args.init_full:
    net.load_state_dict(torch.load(args.init_full, map_location=dev))
opt = torch.optim.AdamW(net.parameters(), lr=args.lr, weight_decay=5e-4)
sched = torch.optim.lr_scheduler.OneCycleLR(opt, max_lr=args.lr, total_steps=args.iters, pct_start=0.05)
rng = random.Random(0)


def aug(i):
    x = X[i]
    if rng.random() < 0.7:     # the zoom network's box is a little off: crop or pad by up to a tenth
        dy0, dy1 = int(rng.uniform(-0.08, 0.1) * H), int(rng.uniform(-0.08, 0.1) * H)
        dx0, dx1 = int(rng.uniform(-0.1, 0.12) * W), int(rng.uniform(-0.1, 0.12) * W)
        pad = cv2.copyMakeBorder(x, 16, 16, 8, 8, cv2.BORDER_REPLICATE)
        x = pad[16 + dy0:16 + H - dy1, 8 + dx0:8 + W - dx1]
        x = cv2.resize(x, (W, H), interpolation=cv2.INTER_AREA)
    if rng.random() < 0.3:     # a far man: few pixels
        s = rng.uniform(0.25, 0.6)
        x = cv2.resize(cv2.resize(x, (max(8, int(W * s)), max(16, int(H * s))), interpolation=cv2.INTER_AREA), (W, H))
    x = x.astype(np.float32) / 255.0
    if rng.random() < 0.5:
        x = x[:, ::-1]
    x = np.clip(x ** rng.uniform(0.75, 1.3) * rng.uniform(0.8, 1.2), 0, 1)
    if rng.random() < 0.3:
        x = np.clip(x + np.random.normal(0, rng.uniform(0.01, 0.04), x.shape), 0, 1)
    if rng.random() < 0.3:
        eh, ew = int(H * rng.uniform(0.15, 0.45)), int(W * rng.uniform(0.3, 1.0))
        y0, x0 = rng.randint(0, H - eh), rng.randint(0, W - ew)
        x = x.copy(); x[y0:y0 + eh, x0:x0 + ew] = rng.uniform(0, 1)
    return np.ascontiguousarray(x.transpose(2, 0, 1), dtype=np.float32)


def batch(P, K):
    chosen = []
    while len(chosen) < P:
        k = rng.choice(real_keys) if (real_keys and rng.random() < args.real_share) else rng.choice(keys)
        if k in chosen:
            continue
        chosen.append(k)
        mates = [m for m in by_seed[k[0]] if m != k and m not in chosen]
        if mates and len(chosen) < P:
            chosen.append(rng.choice(mates))
    xs, ys, idx = [], [], []
    for j, k in enumerate(chosen[:P]):
        for i in rng.sample(ids[k], min(K, len(ids[k]))):
            xs.append(aug(i)); ys.append(j); idx.append(i)
    return torch.from_numpy(np.stack(xs)).to(dev), torch.tensor(ys, device=dev), np.array(idx)


vi = np.flatnonzero(val)
def evaluate():
    net.eval()
    with torch.no_grad():
        Xv = torch.from_numpy(X[vi].astype(np.float32).transpose(0, 3, 1, 2) / 255.0)
        E = torch.cat([net.emb(Xv[i:i + 512].to(dev)) for i in range(0, len(Xv), 512)]).cpu().numpy()
    net.train()
    D = np.maximum(0.0, 2.0 - 2.0 * (E @ E.T))
    iu = np.triu_indices(len(vi), 1)
    s, mn, nt, st = seed[vi], man[vi], night[vi], step[vi]
    ok = (s[iu[0]] == s[iu[1]]) & (np.abs(st[iu[0]] - st[iu[1]]) >= 150)
    out = {}
    for nn_ in (False, True):
        m = ok & (nt[iu[0]] == nn_) & (nt[iu[1]] == nn_)
        d = D[iu][m]; same = (mn[iu[0]] == mn[iu[1]])[m]
        a, b = d[same], d[~same]
        if len(a) and len(b):
            allv = np.concatenate([a, b]); rk = allv.argsort().argsort()
            auc = (rk[len(a):].sum() - len(b) * (len(b) - 1) / 2) / (len(a) * len(b))
            out["night" if nn_ else "day"] = dict(auc=round(float(auc), 4), same=int(len(a)), diff=int(len(b)),
                                                 mates_below_same90=round(float(np.mean(b < np.quantile(a, 0.9))), 3))
    return out


ev = evaluate()
best = float(np.mean([v["auc"] for v in ev.values()]))
print(f"start (init) val {json.dumps(ev)}", flush=True)
torch.save(net.emb.state_dict(), f"{args.out}/reid.pt")
for it in range(1, args.iters + 1):
    x, y, idx = batch(args.P, args.K)
    e, logits = net(x)
    sim = e @ e.t() / 0.1
    n = len(y)
    eye = torch.eye(n, dtype=torch.bool, device=dev)
    sim = sim.masked_fill(eye, -1e9)
    pos = (y[:, None] == y[None, :]) & ~eye
    logp = sim - torch.logsumexp(sim, dim=1, keepdim=True)
    loss = -(logp * pos).sum(1).div(pos.sum(1).clamp(min=1)).mean()
    for a, lg in logits.items():
        t = torch.from_numpy(lab[a][idx]).to(dev)
        if (t >= 0).any():
            loss = loss + args.attr_w * F.cross_entropy(lg, t, ignore_index=-100) / len(ATTRS)
    opt.zero_grad(); loss.backward(); opt.step(); sched.step()
    if it % args.eval_every == 0 or it == args.iters:
        ev = evaluate()
        auc = float(np.mean([v["auc"] for v in ev.values()]))
        mark = ""
        if auc > best:
            best = auc; mark = "  new best"
            torch.save(net.emb.state_dict(), f"{args.out}/reid.pt")
            torch.save(net.state_dict(), f"{args.out}/full.pt")
        print(f"it {it} loss {loss.item():.3f} {time.time() - t0:.0f}s val {json.dumps(ev)}{mark}", flush=True)
emb = Emb().to(dev)
emb.load_state_dict(torch.load(f"{args.out}/reid.pt", map_location=dev))
emb = emb.cpu().eval()
torch.onnx.export(emb, torch.zeros(1, 3, H, W), f"{args.out}/reid.onnx", input_names=["x"], output_names=["e"],
                  opset_version=17, dynamo=False)
json.dump(dict(args=vars(args), best_auc=best), open(f"{args.out}/summary.json", "w"))
print("exported", flush=True)
os._exit(0)
