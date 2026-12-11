"""Thermal identity network (development only): tells a man from his crew mates by how he looks in the THERMAL camera
(garments have their own temperatures: t-shirt 30 C, hoodie 27, work jacket 25, puffer 23.5, masks, gloves, pack/coil cold).

Crops come from dbg/collect_thid.py (data/thid/SEED.json + SEED.npz): the men as v100's thermal feed shows them on patrol.
A small residual net on a 64x64 letterboxed 1-channel crop, supervised contrastive loss with crew mates as hard negatives
plus heads naming top, mask, head, gloves, back item and build. Validated on seeds it never saw:
  crop level : same man (>= GAP_S apart) vs crew mate, AUC, by box height;
  track level: bursts of sightings >= GAP_S apart, each averaged over up to N crops: same man in two bursts vs a mate's burst.
  python thid_train.py --data "data/thid/*.json" --out models/thid_a [--width 32] [--iters 6000]"""
import argparse, glob, json, os, random, time, zlib
import numpy as np
import torch, torch.nn as nn, torch.nn.functional as F
import cv2

ap = argparse.ArgumentParser()
ap.add_argument("--data", default="data/thid/*.json"); ap.add_argument("--out", required=True)
ap.add_argument("--iters", type=int, default=6000); ap.add_argument("--lr", type=float, default=1e-3)
ap.add_argument("--P", type=int, default=48); ap.add_argument("--K", type=int, default=4)
ap.add_argument("--attr_w", type=float, default=1.0); ap.add_argument("--eval_every", type=int, default=500)
ap.add_argument("--width", type=int, default=32); ap.add_argument("--depth", type=int, default=2); ap.add_argument("--dim", type=int, default=64)
ap.add_argument("--val_mod", type=int, default=6); ap.add_argument("--min_h", type=int, default=26)
ap.add_argument("--inside_only", type=int, default=0); ap.add_argument("--eval_only", default="")
args = ap.parse_args()
os.makedirs(args.out, exist_ok=True)
S = 64
GAP_S = 20.0
TOPS = ["tshirt", "hoodie", "hoodie_up", "work_jacket", "puffer"]
ATTRS = {"top": TOPS, "mask": ["", "balaclava", "balaclava3", "gaiter"], "head": ["", "beanie", "cap", "hair_short"],
         "back": ["", "backpack", "cable_coil"], "gloves": [0, 1], "build": None}


def letterbox(c):
    """Crop (h x w, uint8) -> S x S, aspect kept, padded with the crop's own border level."""
    h, w = c.shape
    s = S / float(max(h, w))
    nh, nw = max(1, int(round(h * s))), max(1, int(round(w * s)))
    r = cv2.resize(c, (nw, nh), interpolation=cv2.INTER_AREA if s < 1 else cv2.INTER_LINEAR)
    edge = np.concatenate([c[0], c[-1], c[:, 0], c[:, -1]])
    out = np.full((S, S), int(np.median(edge)), dtype=np.uint8)
    y0, x0 = (S - nh) // 2, (S - nw) // 2
    out[y0:y0 + nh, x0:x0 + nw] = r
    return out


t0 = time.time()
X, seed, man, tt, hh, inside, stage, rng_m = [], [], [], [], [], [], [], []
outfit = {}
files = sorted(glob.glob(args.data))
for f in files:
    try:
        r = json.load(open(f)); z = np.load(f[:-5] + ".npz")["crops"]
    except Exception:
        continue
    if len(z) != len(r["rows"]) or not len(z):
        continue
    for m in r["men"]:
        g = m["garments"]
        back = "backpack" if any(x.startswith("backpack") for x in g) else "cable_coil" if any(x.startswith("cable_coil") for x in g) else ""
        outfit[(r["seed"], m["man"])] = dict(top=next((x for x in g if x in TOPS), ""), mask=next((x for x in g if x in ATTRS["mask"][1:]), ""),
                                             head=next((x for x in g if x in ATTRS["head"][1:]), ""), back=back, gloves=int("gloves" in g), build=m["build"])
    for row, c in zip(r["rows"], z):
        h, w = row[2], row[3]
        if max(h, w) < args.min_h or (args.inside_only and not row[6]):
            continue
        X.append(letterbox(c[:h, :w])); seed.append(r["seed"]); man.append(row[0]); tt.append(row[1]); hh.append(max(row[5][3] - row[5][1], row[5][2] - row[5][0]))
        inside.append(row[6]); stage.append(row[7]); rng_m.append(row[8])
X = np.stack(X); seed = np.array(seed, dtype=object); man = np.array(man); tt = np.array(tt); hh = np.array(hh); inside = np.array(inside)
ATTRS["build"] = sorted({o["build"] for o in outfit.values()})
lab = {a: np.array([vals.index(outfit[(s, m)][a]) if outfit[(s, m)][a] in vals else -100 for s, m in zip(seed, man)]) for a, vals in ATTRS.items()}
val = np.array([zlib.crc32(str(s).encode()) % args.val_mod == 0 for s in seed])
print(f"crops {len(X)} (val {val.sum()}) from {len(set(seed))} seeds, {len(outfit)} men, in {time.time() - t0:.0f}s; builds {ATTRS['build']}", flush=True)
tr_idx = np.flatnonzero(~val)
ids = {}
for i in tr_idx:
    ids.setdefault((seed[i], man[i]), []).append(i)
ids = {k: v for k, v in ids.items() if len(v) >= 2}
by_seed = {}
for k in ids:
    by_seed.setdefault(k[0], []).append(k)
keys = list(ids)
print(f"train identities {len(keys)} in {len(by_seed)} seeds", flush=True)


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
    def __init__(self):
        super().__init__()
        w, d = args.width, args.depth
        c = [w, w * 2, w * 4, w * 8]
        self.stem = nn.Sequential(nn.Conv2d(1, c[0], 3, 1, 1, bias=False), nn.BatchNorm2d(c[0]), nn.ReLU(True))
        self.s1 = nn.Sequential(Block(c[0], c[0], 2), *[Block(c[0], c[0], 1) for _ in range(d - 1)])
        self.s2 = nn.Sequential(Block(c[0], c[1], 2), *[Block(c[1], c[1], 1) for _ in range(d - 1)])
        self.s3 = nn.Sequential(Block(c[1], c[2], 2), *[Block(c[2], c[2], 1) for _ in range(d - 1)])
        self.s4 = nn.Sequential(Block(c[2], c[3], 2), *[Block(c[3], c[3], 1) for _ in range(d - 1)])
        self.fc = nn.Linear(c[3], args.dim); self.bn = nn.BatchNorm1d(args.dim)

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
        return F.normalize(self.emb.bn(self.emb.fc(f)), dim=1), {a: h(f) for a, h in self.heads.items()}


dev = torch.device("cuda")
net = Net().to(dev)
rng = random.Random(0)


def aug(i):
    x = X[i]
    if rng.random() < 0.7:                      # the detector's box is a little off
        p = 8
        pad = cv2.copyMakeBorder(x, p, p, p, p, cv2.BORDER_REPLICATE)
        d = [int(rng.uniform(-0.09, 0.09) * S) for _ in range(4)]
        x = cv2.resize(pad[p + d[0]:p + S - d[1], p + d[2]:p + S - d[3]], (S, S), interpolation=cv2.INTER_LINEAR)
    if rng.random() < 0.3:                      # a far man: few pixels
        s = rng.uniform(0.4, 0.8)
        x = cv2.resize(cv2.resize(x, (int(S * s), int(S * s)), interpolation=cv2.INTER_AREA), (S, S), interpolation=cv2.INTER_LINEAR)
    x = x.astype(np.float32) / 255.0
    if rng.random() < 0.5:
        x = x[:, ::-1]
    x = np.clip(x * rng.uniform(0.97, 1.03) + rng.uniform(-0.015, 0.015), 0, 1)       # the grey level IS the signal: barely touched
    if rng.random() < 0.3:
        x = np.clip(x + np.random.normal(0, rng.uniform(0.004, 0.015), x.shape), 0, 1)
    return np.ascontiguousarray(x[None], dtype=np.float32)


def batch(P, K):
    chosen = []
    while len(chosen) < P:
        k = rng.choice(keys)
        if k in chosen:
            continue
        chosen.append(k)
        mates = [m for m in by_seed[k[0]] if m != k and m not in chosen]
        rng.shuffle(mates)
        for m in mates[:2]:
            if len(chosen) < P:
                chosen.append(m)
    xs, ys, idx = [], [], []
    for j, k in enumerate(chosen[:P]):
        v = ids[k]
        for i in (rng.sample(v, K) if len(v) >= K else [rng.choice(v) for _ in range(K)]):
            xs.append(aug(i)); ys.append(j); idx.append(i)
    return torch.from_numpy(np.stack(xs)).to(dev), torch.tensor(ys, device=dev), np.array(idx)


def auc_of(a, b):
    """P(distance of a same-man pair < distance of a mate pair)."""
    if not len(a) or not len(b):
        return None
    allv = np.concatenate([a, b]); rk = allv.argsort().argsort()
    return float((rk[len(a):].sum() - len(b) * (len(b) - 1) / 2) / (len(a) * len(b)))


vi = np.flatnonzero(val)
def embed_val():
    net.eval()
    with torch.no_grad():
        Xv = torch.from_numpy(X[vi].astype(np.float32)[:, None] / 255.0)
        E, L = [], {a: [] for a in ATTRS}
        for i in range(0, len(Xv), 1024):
            e, lg = net(Xv[i:i + 1024].to(dev))
            E.append(e.cpu().numpy())
            for a in ATTRS: L[a].append(lg[a].argmax(1).cpu().numpy())
    net.train()
    return np.concatenate(E), {a: np.concatenate(v) for a, v in L.items()}


def evaluate(full=False):
    E, L = embed_val()
    s, mn, t, h = seed[vi], man[vi], tt[vi], hh[vi]
    out = {}
    out["attr_acc"] = {a: round(float(np.mean(L[a][lab[a][vi] >= 0] == lab[a][vi][lab[a][vi] >= 0])), 3) for a in ATTRS}
    # crop level, inside each seed
    same_d, mate_d, same_h, mate_h = [], [], [], []
    tr_same, tr_mate = {1: [], 3: [], 8: []}, {1: [], 3: [], 8: []}
    r2 = random.Random(1)
    for sd in sorted(set(s)):
        ix = np.flatnonzero(s == sd)
        if len(ix) > 600:
            ix = np.sort(np.array(r2.sample(list(ix), 600)))
        D = np.maximum(0.0, 2.0 - 2.0 * (E[ix] @ E[ix].T))
        iu = np.triu_indices(len(ix), 1)
        a, b = ix[iu[0]], ix[iu[1]]
        sm = mn[a] == mn[b]
        ok = ~sm | (np.abs(t[a] - t[b]) >= GAP_S)
        d = D[iu]
        same_d.append(d[sm & ok]); mate_d.append(d[~sm]); same_h.append(np.minimum(h[a], h[b])[sm & ok]); mate_h.append(np.minimum(h[a], h[b])[~sm])
        # track level: a man's sightings fall into bursts (one pass of the drone) separated by >= GAP_S; a burst's look is
        # the mean of up to n of its crops. Same man in two different bursts vs a crew mate's burst.
        bursts = []
        for k in sorted(set(mn[ix])):
            jx = ix[mn[ix] == k]
            jx = jx[np.argsort(t[jx])]
            cut = [0] + [q for q in range(1, len(jx)) if t[jx[q]] - t[jx[q - 1]] >= GAP_S] + [len(jx)]
            for q in range(len(cut) - 1):
                bursts.append((k, jx[cut[q]:cut[q + 1]]))
        for n in tr_same:
            proto = []
            for k, jx in bursts:
                p1 = E[jx[:n]].mean(0)
                proto.append((k, p1 / max(1e-9, np.linalg.norm(p1)), len(jx)))
            for i1 in range(len(proto)):
                for i2 in range(i1 + 1, len(proto)):
                    if min(proto[i1][2], proto[i2][2]) < min(n, 2) and n > 1:
                        continue                                   # a burst too short to average
                    dd = float(2.0 - 2.0 * proto[i1][1] @ proto[i2][1])
                    (tr_same if proto[i1][0] == proto[i2][0] else tr_mate)[n].append(dd)
    same_d, mate_d, same_h, mate_h = map(np.concatenate, (same_d, mate_d, same_h, mate_h))
    out["crop"] = dict(auc=round(auc_of(same_d, mate_d) or 0, 4), same=len(same_d), mates=len(mate_d),
                       mates_below_same90=round(float(np.mean(mate_d < np.quantile(same_d, 0.9))), 3))
    for lo, hi in ((26, 40), (40, 60), (60, 999)):
        a = same_d[(same_h >= lo) & (same_h < hi)]; b = mate_d[(mate_h >= lo) & (mate_h < hi)]
        if len(a) > 50 and len(b) > 50:
            out[f"crop_{lo}-{hi}px"] = round(auc_of(a, b), 4)
    for n in tr_same:
        a, b = np.array(tr_same[n]), np.array(tr_mate[n])
        if len(a) > 10 and len(b) > 10:
            out[f"track_{n}"] = dict(auc=round(auc_of(a, b), 4), same=len(a), mates=len(b),
                                     mates_below_same90=round(float(np.mean(b < np.quantile(a, 0.9))), 3),
                                     same_above_mate10=round(float(np.mean(a > np.quantile(b, 0.1))), 3))
    return out


if args.eval_only:
    net.load_state_dict(torch.load(args.eval_only, map_location=dev))
    print(json.dumps(evaluate(), indent=1)); os._exit(0)
opt = torch.optim.AdamW(net.parameters(), lr=args.lr, weight_decay=5e-4)
sched = torch.optim.lr_scheduler.OneCycleLR(opt, max_lr=args.lr, total_steps=args.iters, pct_start=0.05)
best = -1.0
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
        t_ = torch.from_numpy(lab[a][idx]).to(dev)
        if (t_ >= 0).any():
            loss = loss + args.attr_w * F.cross_entropy(lg, t_, ignore_index=-100) / len(ATTRS)
    opt.zero_grad(); loss.backward(); opt.step(); sched.step()
    if it % args.eval_every == 0 or it == args.iters:
        ev = evaluate()
        score = ev.get("track_3", {}).get("auc", ev["crop"]["auc"])
        mark = ""
        if score > best:
            best = score; mark = "  new best"
            torch.save(net.state_dict(), f"{args.out}/full.pt")
        print(f"it {it} loss {loss.item():.3f} {time.time() - t0:.0f}s val {json.dumps(ev)}{mark}", flush=True)
net.load_state_dict(torch.load(f"{args.out}/full.pt", map_location=dev))
emb = net.emb.cpu().eval()
torch.onnx.export(emb, torch.zeros(1, 1, S, S), f"{args.out}/thid.onnx", input_names=["x"], output_names=["e"], opset_version=17, dynamo=False)
json.dump(dict(args=vars(args), best=best, final=evaluate() if False else None), open(f"{args.out}/summary.json", "w"))
print("exported", os.path.getsize(f"{args.out}/thid.onnx"), "bytes", flush=True)
os._exit(0)
