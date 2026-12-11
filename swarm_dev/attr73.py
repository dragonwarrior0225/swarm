"""A network that names what a thief wears, trained on close-ups (development only).

Same residual net as the look network (reid72.py), started from its weights, with one head per garment slot: the top
with its colour (5 x 7), the trousers with their colour (3 x 4), what is on the head with its colour, what is on the
back with its colour, the mask, the build, shoes, gloves, bolt cutters. Crew mates almost never share top, colour,
back and head (0.3 % of pairs on v57's own close-ups), so naming these well tells a man from his mates.
Trained on rendered close-ups (crops/gen) and the agent's own (crops/tr2); validated on crops/tr (other seeds).

  python attr73.py --out models/attr_a [--iters 6000]
"""
import argparse, glob, json, os, random, time
import numpy as np
import torch, torch.nn as nn, torch.nn.functional as F
import cv2

ap = argparse.ArgumentParser()
ap.add_argument("--train", default="crops/gen/*.npz,crops/tr2s/*.npz"); ap.add_argument("--val", default="crops/tr/*.npz")
ap.add_argument("--out", required=True); ap.add_argument("--init", default="models/reid_g3/reid.pt")
ap.add_argument("--iters", type=int, default=6000); ap.add_argument("--lr", type=float, default=3e-4)
ap.add_argument("--bs", type=int, default=192); ap.add_argument("--real_share", type=float, default=0.3)
ap.add_argument("--eval_every", type=int, default=500); ap.add_argument("--width", type=int, default=32)
args = ap.parse_args()
os.makedirs(args.out, exist_ok=True)
H, W = 128, 64
TOPS = ["hoodie", "hoodie_up", "work_jacket", "puffer", "tshirt"]; BOTTOMS = ["work_trousers", "jeans", "cargo"]
HEADS_ = ["beanie", "cap", "hair_short"]; BACKS = ["backpack", "coil"]; MASKS = ["", "balaclava", "balaclava3", "gaiter"]
BUILDS = ["standard", "tall", "heavy", "stocky", "tall_heavy", "slim"]
SLOTS = {"top": 35, "bottom": 12, "head": 16, "back": 9, "mask": 4, "build": 6, "shoes": 2, "gloves": 2, "cutters": 2}


def labels(a):
    """Class index per slot, -100 when the value is unknown."""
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
        if len(m):
            c = d["crops"]
            if c.shape[1] != H:
                import cv2
                c = np.stack([cv2.resize(x, (W, H), interpolation=cv2.INTER_AREA) for x in c])
            X.append(c); meta.extend(m)
    X = np.concatenate(X)
    lab = {s: np.array([labels(m["attrs"])[s] for m in meta]) for s in SLOTS}
    return X, meta, lab


t0 = time.time()
Xt, Mt, Lt = load(args.train)
Xv, Mv, Lv = load(args.val)
real_t = np.array([m.get("src") != "gen" for m in Mt])
gen_i, real_i = np.flatnonzero(~real_t), np.flatnonzero(real_t)
print(f"train {len(Xt)} ({len(real_i)} real), val {len(Xv)} in {time.time() - t0:.0f}s", flush=True)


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

    def feat(self, x):
        return self.s4(self.s3(self.s2(self.s1(self.stem(x - 0.5))))).mean(dim=(2, 3))


class Attr(nn.Module):
    def __init__(self, width=32):
        super().__init__()
        self.emb = Emb(width)
        self.drop = nn.Dropout(0.2)
        self.heads = nn.ModuleDict({s: nn.Linear(width * 8, n) for s, n in SLOTS.items()})

    def forward(self, x):
        f = self.drop(self.emb.feat(x))
        return torch.cat([F.log_softmax(self.heads[s](f), 1) for s in SLOTS], 1)


dev = torch.device("cuda")
net = Attr(args.width).to(dev)
if args.init:
    net.emb.load_state_dict(torch.load(args.init, map_location=dev))
opt = torch.optim.AdamW(net.parameters(), lr=args.lr, weight_decay=5e-4)
sched = torch.optim.lr_scheduler.OneCycleLR(opt, max_lr=args.lr, total_steps=args.iters, pct_start=0.05)
rng = random.Random(0)
OFF = np.cumsum([0] + list(SLOTS.values()))


def aug(x):
    if rng.random() < 0.7:     # the zoom network's box is a little off
        dy0, dy1 = int(rng.uniform(-0.08, 0.1) * H), int(rng.uniform(-0.08, 0.1) * H)
        dx0, dx1 = int(rng.uniform(-0.1, 0.12) * W), int(rng.uniform(-0.1, 0.12) * W)
        pad = cv2.copyMakeBorder(x, 16, 16, 8, 8, cv2.BORDER_REPLICATE)
        x = cv2.resize(pad[16 + dy0:16 + H - dy1, 8 + dx0:8 + W - dx1], (W, H), interpolation=cv2.INTER_AREA)
    if rng.random() < 0.25:    # a far man: few pixels
        s = rng.uniform(0.3, 0.6)
        x = cv2.resize(cv2.resize(x, (max(8, int(W * s)), max(16, int(H * s))), interpolation=cv2.INTER_AREA), (W, H))
    x = x.astype(np.float32) / 255.0
    if rng.random() < 0.5:
        x = x[:, ::-1]
    x = np.clip(x ** rng.uniform(0.85, 1.15) * rng.uniform(0.9, 1.1), 0, 1)
    if rng.random() < 0.3:
        x = np.clip(x + np.random.normal(0, rng.uniform(0.01, 0.03), x.shape), 0, 1)
    return np.ascontiguousarray(x.transpose(2, 0, 1), dtype=np.float32)


def predict(X):
    net.eval()
    out = []
    with torch.no_grad():
        for i in range(0, len(X), 512):
            x = torch.from_numpy(X[i:i + 512].astype(np.float32).transpose(0, 3, 1, 2) / 255.0).to(dev)
            out.append(net(x).cpu().numpy())
    net.train()
    return np.concatenate(out)


def auc(d, y):
    if y.all() or not y.any():
        return float("nan")
    r = d.argsort().argsort()
    return 1.0 - (r[y].sum() - y.sum() * (y.sum() - 1) / 2) / (y.sum() * (~y).sum())


night_v = np.array([bool(m["night"]) for m in Mv])
seed_v = np.array([str(m["seed"]) for m in Mv]); man_v = np.array([m["man"] for m in Mv]); step_v = np.array([m["step"] for m in Mv])
iu = np.triu_indices(len(Xv), 1)
okp = (seed_v[iu[0]] == seed_v[iu[1]]) & (np.abs(step_v[iu[0]] - step_v[iu[1]]) >= 150)
pa, pb = iu[0][okp], iu[1][okp]
same_p = man_v[pa] == man_v[pb]


def evaluate():
    L = predict(Xv)
    res = {}
    for name, sel in (("day", ~night_v), ("night", night_v)):
        r = {}
        for j, s in enumerate(SLOTS):
            lab = Lv[s]; ok = sel & (lab >= 0)
            r[s] = round(float(np.mean(L[ok, OFF[j]:OFF[j + 1]].argmax(1) == lab[ok])), 3)
        res[name] = r
    M = np.zeros(len(pa))
    for j, s in enumerate(SLOTS):
        p = np.exp(L[:, OFF[j]:OFF[j + 1]])
        M -= np.log(np.sum(p[pa] * p[pb], axis=1) + 1e-4)
    for name, sel in (("day", ~night_v[pa] & ~night_v[pb]), ("night", night_v[pa] & night_v[pb])):
        res[name]["match_auc"] = round(float(auc(M[sel], same_p[sel])), 4)
    return res


best = -1.0
for it in range(1, args.iters + 1):
    idx = [rng.choice(real_i) if (len(real_i) and rng.random() < args.real_share) else rng.choice(gen_i) for _ in range(args.bs)]
    x = torch.from_numpy(np.stack([aug(Xt[i]) for i in idx])).to(dev)
    logp = net(x)
    loss = 0.0
    for j, s in enumerate(SLOTS):
        t = torch.from_numpy(Lt[s][idx]).to(dev)
        loss = loss + F.nll_loss(logp[:, OFF[j]:OFF[j + 1]], t, ignore_index=-100)
    opt.zero_grad(); loss.backward(); opt.step(); sched.step()
    if it % args.eval_every == 0 or it == args.iters:
        ev = evaluate()
        score = (ev["day"]["match_auc"] + ev["night"]["match_auc"]) / 2
        mark = ""
        if score > best:
            best = score; mark = "  new best"
            torch.save(net.state_dict(), f"{args.out}/attr.pt")
        print(f"it {it} loss {float(loss):.3f} {time.time() - t0:.0f}s {json.dumps(ev)}{mark}", flush=True)
net.load_state_dict(torch.load(f"{args.out}/attr.pt", map_location=dev))
net = net.cpu().eval()
torch.onnx.export(net, torch.zeros(1, 3, H, W), f"{args.out}/attr.onnx", input_names=["x"], output_names=["logp"],
                  opset_version=17, dynamo=False)
json.dump(dict(args=vars(args), best=best, slots=SLOTS), open(f"{args.out}/summary.json", "w"))
print("exported", flush=True)
os._exit(0)
