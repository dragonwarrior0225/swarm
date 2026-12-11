"""One identity network for the same-man rule (development only): a look embedding and the garment slots from one pass.

Trained on the agent's own close-ups (dbg/collect_crops*.py) at RES x RES/2, with the supervised contrastive loss over
batches built from whole crews (crew mates under the same light are the negatives that matter) plus cross-entropy on
each garment slot (attr73's slots, so the agent's outfit mismatch reads it unchanged). Model choice: the mean over day
and night of the joint AUC (logistic of look distance and outfit mismatch) on held-out seeds, same man vs crew mate,
looks at least 15 s apart.

  python id80.py --train "crops/hr5/*.npz,crops/tr2/*.npz" --val "crops/tr/*.npz" --res 256 --out models/id80
"""
import argparse, glob, json, os, random, time, zlib
import numpy as np
import torch, torch.nn as nn, torch.nn.functional as F
import cv2

ap = argparse.ArgumentParser()
ap.add_argument("--train", required=True); ap.add_argument("--val", default="crops/tr/*.npz")
ap.add_argument("--hold", type=int, default=0, help="also hold out train seeds with crc %% hold == 0 (0: none)")
ap.add_argument("--out", required=True); ap.add_argument("--init", default="")
ap.add_argument("--res", type=int, default=128); ap.add_argument("--width", type=int, default=32)
ap.add_argument("--iters", type=int, default=20000); ap.add_argument("--lr", type=float, default=1e-3)
ap.add_argument("--P", type=int, default=32); ap.add_argument("--K", type=int, default=4)
ap.add_argument("--attr_w", type=float, default=1.0); ap.add_argument("--temp", type=float, default=0.1)
ap.add_argument("--gen_share", type=float, default=0.15, help="share of batch identities from rendered crops")
ap.add_argument("--eval_every", type=int, default=1000)
ap.add_argument("--init_emb", default="", help="reid72-style Emb weights (reid.pt): use that backbone and start from them")
args = ap.parse_args()
os.makedirs(args.out, exist_ok=True)
H, W = args.res, args.res // 2
TOPS = ["hoodie", "hoodie_up", "work_jacket", "puffer", "tshirt"]; BOTTOMS = ["work_trousers", "jeans", "cargo"]
HEADS_ = ["beanie", "cap", "hair_short"]; BACKS = ["backpack", "coil"]; MASKS = ["", "balaclava", "balaclava3", "gaiter"]
BUILDS = ["standard", "tall", "heavy", "stocky", "tall_heavy", "slim"]
SLOTS = {"top": 35, "bottom": 12, "head": 16, "back": 9, "mask": 4, "build": 6, "shoes": 2, "gloves": 2, "cutters": 2}
OFF = np.cumsum([0] + list(SLOTS.values()))


def labels(a):
    def idx(lst, v):
        return lst.index(v) if v in lst else None
    out = {}
    t, tc = idx(TOPS, a.get("top")), a.get("top_c", -1)
    out["top"] = t * 7 + tc if t is not None and 0 <= tc < 7 else -100
    b, bc = idx(BOTTOMS, a.get("bottom")), a.get("bottom_c", -1)
    out["bottom"] = b * 4 + bc if b is not None and 0 <= bc < 4 else -100
    h = a.get("head", "")
    out["head"] = 0 if h == "" else (1 + HEADS_.index(h) * 5 + a.get("head_c", 0) if h in HEADS_ and 0 <= a.get("head_c", -1) < 5 else -100)
    k = a.get("back", "")
    out["back"] = 0 if k == "" else (1 + BACKS.index(k) * 4 + a.get("back_c", 0) if k in BACKS and 0 <= a.get("back_c", -1) < 4 else -100)
    m = idx(MASKS, a.get("mask", "")); out["mask"] = m if m is not None else -100
    bd = idx(BUILDS, a.get("build")); out["build"] = bd if bd is not None else -100
    out["shoes"] = {"trainers": 0, "work_boots": 1}.get(a.get("shoes"), -100)
    out["gloves"] = int(a["gloves"]) if a.get("gloves") in (0, 1) else -100
    out["cutters"] = int(a["cutters"]) if a.get("cutters") in (0, 1) else -100
    return out


def load(pattern):
    X, meta = [], []
    for f in sorted({f for p in pattern.split(",") for f in glob.glob(p)}):
        try:
            d = np.load(f); m = json.loads(str(d["meta"]))
        except Exception:  # noqa: BLE001
            continue
        if not len(m):
            continue
        c = d["crops"]
        if c.shape[1] != H:
            c = np.stack([cv2.resize(x, (W, H), interpolation=cv2.INTER_AREA if x.shape[0] > H else cv2.INTER_LINEAR) for x in c])
        gen = "/gen" in f
        for q in m:
            q["_gen"] = gen
        X.append(c); meta.extend(m)
    return np.concatenate(X), meta


t0 = time.time()
Xt, Mt = load(args.train)
Xv, Mv = load(args.val)
if args.hold:
    keep = np.array([zlib.crc32(str(m["seed"]).encode()) % args.hold != 0 for m in Mt])
    Xv = np.concatenate([Xv, Xt[~keep]]); Mv = Mv + [m for m, k in zip(Mt, keep) if not k]
    Xt = Xt[keep]; Mt = [m for m, k in zip(Mt, keep) if k]
print(f"train {len(Xt)} crops ({sum(m['_gen'] for m in Mt)} rendered), val {len(Xv)}, loaded in {time.time() - t0:.0f}s", flush=True)
LAB = np.array([[labels(m["attrs"])[s] for s in SLOTS] for m in Mt], dtype=np.int64)
ids = {}
for i, m in enumerate(Mt):
    ids.setdefault((str(m["seed"]), int(m["man"])), []).append(i)
by_seed = {}
for k in ids:
    by_seed.setdefault(k[0], []).append(k)
real_ids = {k: [i for i in v if not Mt[i]["_gen"]] for k, v in ids.items()}
real_keys = [k for k in ids if real_ids[k]]
gen_keys = [k for k in ids if not real_ids[k]]
print(f"identities: real {len(real_keys)}, rendered {len(gen_keys)}", flush=True)


class Block(nn.Module):
    def __init__(self, i, o, s):
        super().__init__()
        self.c1 = nn.Conv2d(i, o, 3, s, 1, bias=False); self.b1 = nn.BatchNorm2d(o)
        self.c2 = nn.Conv2d(o, o, 3, 1, 1, bias=False); self.b2 = nn.BatchNorm2d(o)
        self.sc = None if (i == o and s == 1) else nn.Sequential(nn.Conv2d(i, o, 1, s, bias=False), nn.BatchNorm2d(o))

    def forward(self, x):
        y = F.relu(self.b1(self.c1(x)))
        y = self.b2(self.c2(y))
        return F.relu(y + (x if self.sc is None else self.sc(x)))


class Net(nn.Module):
    def __init__(self, width, dim=128):
        super().__init__()
        c = [width, width * 2, width * 4, width * 8]
        stride0 = 2 if H <= 128 else 4
        self.stem = nn.Sequential(nn.Conv2d(3, c[0], 5 if stride0 == 4 else 3, 2, 2 if stride0 == 4 else 1, bias=False),
                                  nn.BatchNorm2d(c[0]), nn.ReLU(True),
                                  *( [nn.Conv2d(c[0], c[0], 3, 2, 1, bias=False), nn.BatchNorm2d(c[0]), nn.ReLU(True)] if stride0 == 4 else []))
        layers, i = [], c[0]
        for k, o in enumerate(c):
            layers += [Block(i, o, 1 if k == 0 else 2), Block(o, o, 1)]
            i = o
        self.body = nn.Sequential(*layers)
        self.emb = nn.Linear(c[3], dim)
        self.drop = nn.Dropout(0.2)
        self.heads = nn.ModuleList([nn.Linear(c[3], n) for n in SLOTS.values()])

    def forward(self, x):
        f = self.body(self.stem(x))
        f = f.mean(dim=(2, 3))
        e = F.normalize(self.emb(f), dim=1)
        g = self.drop(f)
        logp = torch.cat([F.log_softmax(h(g), 1) for h in self.heads], 1)
        return e, logp


class EmbNet(nn.Module):
    """reid72's look network (stem, four stages, fc, bn) with the garment heads on its pooled feature."""

    def __init__(self, width, dim=128, depth=2):
        super().__init__()
        c = [width, width * 2, width * 4, width * 8]
        self.stem = nn.Sequential(nn.Conv2d(3, c[0], 3, 2, 1, bias=False), nn.BatchNorm2d(c[0]), nn.ReLU(True))
        self.s1 = nn.Sequential(Block(c[0], c[0], 1), *[Block(c[0], c[0], 1) for _ in range(depth - 1)])
        self.s2 = nn.Sequential(Block(c[0], c[1], 2), *[Block(c[1], c[1], 1) for _ in range(depth - 1)])
        self.s3 = nn.Sequential(Block(c[1], c[2], 2), *[Block(c[2], c[2], 1) for _ in range(depth - 1)])
        self.s4 = nn.Sequential(Block(c[2], c[3], 2), *[Block(c[3], c[3], 1) for _ in range(depth - 1)])
        self.fc = nn.Linear(c[3], dim)
        self.bn = nn.BatchNorm1d(dim)
        self.drop = nn.Dropout(0.2)
        self.heads = nn.ModuleList([nn.Linear(c[3], n) for n in SLOTS.values()])

    def forward(self, x):
        f = self.s4(self.s3(self.s2(self.s1(self.stem(x - 0.5))))).mean(dim=(2, 3))
        e = F.normalize(self.bn(self.fc(f)), dim=1)
        g = self.drop(f)
        return e, torch.cat([F.log_softmax(h(g), 1) for h in self.heads], 1)


dev = torch.device("cuda")
if args.init_emb:
    net = EmbNet(args.width).to(dev)
    missing, unexpected = net.load_state_dict(torch.load(args.init_emb, map_location=dev), strict=False)
    print("started from", args.init_emb, "| new:", sorted({k.split(".")[0] for k in missing}), flush=True)
else:
    net = Net(args.width).to(dev)
if args.init:
    net.load_state_dict(torch.load(args.init, map_location=dev))
opt = torch.optim.AdamW(net.parameters(), lr=args.lr, weight_decay=5e-4)
sched = torch.optim.lr_scheduler.OneCycleLR(opt, max_lr=args.lr, total_steps=args.iters, pct_start=0.05)
rng = random.Random(0)


def aug(x):
    if rng.random() < 0.7:     # the zoom network's box is a little off
        dy0, dy1 = int(rng.uniform(-0.08, 0.1) * H), int(rng.uniform(-0.08, 0.1) * H)
        dx0, dx1 = int(rng.uniform(-0.1, 0.12) * W), int(rng.uniform(-0.1, 0.12) * W)
        py, px = H // 8, W // 8
        pad = cv2.copyMakeBorder(x, py, py, px, px, cv2.BORDER_REPLICATE)
        x = cv2.resize(pad[py + dy0:py + H - dy1, px + dx0:px + W - dx1], (W, H), interpolation=cv2.INTER_AREA)
    if rng.random() < 0.3:     # a far man: few pixels
        s = rng.uniform(0.2, 0.6)
        x = cv2.resize(cv2.resize(x, (max(8, int(W * s)), max(16, int(H * s))), interpolation=cv2.INTER_AREA), (W, H))
    x = x.astype(np.float32) / 255.0
    if rng.random() < 0.5:
        x = x[:, ::-1]
    x = np.clip(x ** rng.uniform(0.75, 1.3) * rng.uniform(0.8, 1.2), 0, 1)
    if rng.random() < 0.3:
        x = np.clip(x + np.random.normal(0, rng.uniform(0.01, 0.04), x.shape), 0, 1)
    if rng.random() < 0.25:
        eh, ew = int(H * rng.uniform(0.15, 0.4)), int(W * rng.uniform(0.3, 1.0))
        y0, x0 = rng.randint(0, H - eh), rng.randint(0, W - ew)
        x = x.copy(); x[y0:y0 + eh, x0:x0 + ew] = rng.uniform(0, 1)
    return np.ascontiguousarray(x.transpose(2, 0, 1), dtype=np.float32)


def batch():
    chosen = []
    while len(chosen) < args.P:
        pool = gen_keys if (gen_keys and rng.random() < args.gen_share) else real_keys
        k = rng.choice(pool)
        if k in chosen:
            continue
        crew = [q for q in by_seed[k[0]] if q not in chosen]
        rng.shuffle(crew)
        chosen.extend(crew[:args.P - len(chosen)])
    xs, ys, idx = [], [], []
    for j, k in enumerate(chosen):
        src = real_ids[k] if (real_ids[k] and rng.random() < 0.8) else ids[k]
        for i in rng.sample(src, min(args.K, len(src))):
            xs.append(aug(Xt[i])); ys.append(j); idx.append(i)
    return torch.from_numpy(np.stack(xs)).to(dev), torch.tensor(ys, device=dev), np.array(idx)


vseed = np.array([str(m["seed"]) for m in Mv]); vman = np.array([m["man"] for m in Mv])
vnight = np.array([bool(m["night"]) for m in Mv]); vstep = np.array([m["step"] for m in Mv])
iu = np.triu_indices(len(Mv), 1)
okp = (vseed[iu[0]] == vseed[iu[1]]) & (np.abs(vstep[iu[0]] - vstep[iu[1]]) >= 150)
PA, PB = iu[0][okp], iu[1][okp]
SAME = vman[PA] == vman[PB]


def auc(s, y):
    if y.all() or not y.any():
        return float("nan")
    r = s.argsort().argsort()
    return float(1.0 - (r[y].sum() - y.sum() * (y.sum() - 1) / 2) / (y.sum() * (~y).sum()))


def logit_fit(Fs, y):
    Fm = np.column_stack([np.ones(len(y))] + Fs); w = np.zeros(Fm.shape[1])
    for _ in range(50):
        p = 1 / (1 + np.exp(-np.clip(Fm @ w, -30, 30))); g = Fm.T @ (p - y) + 1e-3 * w
        Hs = (Fm * (p * (1 - p))[:, None]).T @ Fm + 1e-3 * np.eye(len(w)); w -= np.linalg.solve(Hs, g)
    return w


def evaluate():
    net.eval()
    E, L = [], []
    with torch.no_grad():
        for i in range(0, len(Xv), 256):
            xb = torch.from_numpy(Xv[i:i + 256].astype(np.float32).transpose(0, 3, 1, 2) / 255.0).to(dev)
            e, lp = net(xb)
            e2, lp2 = net(torch.flip(xb, dims=[3]))
            E.append(F.normalize(e + e2, dim=1).cpu().numpy()); L.append(((lp.exp() + lp2.exp()) / 2).cpu().numpy())
    net.train()
    E, P = np.concatenate(E), np.concatenate(L)
    d = np.sum((E[PA] - E[PB]) ** 2, axis=1)
    mis = np.zeros(len(PA))
    for j in range(len(SLOTS)):
        mis -= np.log(np.sum(P[PA, OFF[j]:OFF[j + 1]] * P[PB, OFF[j]:OFF[j + 1]], axis=1) + 1e-4)
    out = {}
    for name, sel in (("day", ~vnight[PA] & ~vnight[PB]), ("night", vnight[PA] & vnight[PB])):
        y = SAME[sel]
        w = logit_fit([d[sel], mis[sel]], y.astype(float))
        joint = -(w[0] + w[1] * d[sel] + w[2] * mis[sel])
        out[name] = dict(look=round(auc(d[sel], y), 4), outfit=round(auc(mis[sel], y), 4), joint=round(auc(joint, y), 4),
                         pairs=int(sel.sum()))
    return out


best = -1.0
for it in range(1, args.iters + 1):
    x, y, idx = batch()
    e, logp = net(x)
    sim = e @ e.t() / args.temp
    n = len(y)
    eye = torch.eye(n, dtype=torch.bool, device=dev)
    sim = sim.masked_fill(eye, -1e9)
    pos = (y[:, None] == y[None, :]) & ~eye
    lsm = sim - torch.logsumexp(sim, dim=1, keepdim=True)
    loss = -(lsm * pos).sum(1).div(pos.sum(1).clamp(min=1)).mean()
    t = torch.from_numpy(LAB[idx]).to(dev)
    la = 0.0
    for j in range(len(SLOTS)):
        tj = t[:, j]
        if (tj >= 0).any():
            la = la + F.nll_loss(logp[:, OFF[j]:OFF[j + 1]], tj, ignore_index=-100)
    loss = loss + args.attr_w * la / len(SLOTS)
    opt.zero_grad(); loss.backward(); opt.step(); sched.step()
    if it % args.eval_every == 0 or it == args.iters:
        ev = evaluate()
        score = (ev["day"]["joint"] + ev["night"]["joint"]) / 2
        mark = ""
        if score > best:
            best, mark = score, "  new best"
            torch.save(net.state_dict(), f"{args.out}/id.pt")
        print(f"it {it} loss {loss.item():.3f} {time.time() - t0:.0f}s {json.dumps(ev)}{mark}", flush=True)


class Export(nn.Module):
    def __init__(self, n):
        super().__init__(); self.n = n

    def forward(self, x):
        e, lp = self.n(x)
        return e, lp


net.load_state_dict(torch.load(f"{args.out}/id.pt", map_location=dev))
ex = Export(net).cpu().eval()
torch.onnx.export(ex, torch.zeros(1, 3, H, W), f"{args.out}/id.onnx", input_names=["x"], output_names=["e", "logp"],
                  opset_version=17, dynamo=False)
json.dump(dict(args=vars(args), best=best, slots=SLOTS), open(f"{args.out}/summary.json", "w"))
print("exported", flush=True)
os._exit(0)
