"""How well a look network's garment heads name what a man wears on the agent's real close-ups, and whether matching
outfits tells a man from his crew mates better than the look distance (development only).

Pairs as in dbg/reid_calib.py: crops of one seed at least 15 s apart, same man vs crew mate. Outfit match of two crops:
sum over garment heads of log(sum_v p1(v) p2(v)), the log chance both name the same value.

  python dbg/attr_eval.py "VAL_GLOB" FULL_PT [WIDTH] [DEPTH]
"""
import glob, json, sys
import numpy as np
import torch, torch.nn as nn, torch.nn.functional as F

val, path = sys.argv[1], sys.argv[2]
WIDTH = int(sys.argv[3]) if len(sys.argv) > 3 else 32
DEPTH = int(sys.argv[4]) if len(sys.argv) > 4 else 2
ATTRS = {"top": ["hoodie", "hoodie_up", "work_jacket", "puffer", "tshirt"], "top_c": list(range(7)),
         "bottom": ["work_trousers", "jeans", "cargo"], "bottom_c": list(range(4)), "back": ["", "backpack", "coil"],
         "head": ["", "beanie", "cap", "hair_short"], "mask": ["", "balaclava", "balaclava3", "gaiter"],
         "build": ["standard", "tall", "heavy", "stocky", "tall_heavy", "slim"], "gloves": [0, 1], "cutters": [0, 1]}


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
    def __init__(self, width=WIDTH, dim=128, depth=DEPTH):
        super().__init__()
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


class Net(nn.Module):
    def __init__(self):
        super().__init__()
        self.emb = Emb()
        self.heads = nn.ModuleDict({a: nn.Linear(WIDTH * 8, len(v)) for a, v in ATTRS.items()})

    def forward(self, x):
        f = self.emb.feat(x)
        e = F.normalize(self.emb.bn(self.emb.fc(f)), dim=1)
        return e, {a: h(f) for a, h in self.heads.items()}


X, meta = [], []
for f in sorted({f for p in val.split(",") for f in glob.glob(p)}):
    try:
        d = np.load(f); m = json.loads(str(d["meta"]))
    except Exception:  # noqa: BLE001
        continue
    if len(m):
        X.append(d["crops"]); meta.extend(m)
X = np.concatenate(X)
net = Net().cuda().eval()
net.load_state_dict(torch.load(path, map_location="cuda"))
E, P = [], {a: [] for a in ATTRS}
with torch.no_grad():
    for i in range(0, len(X), 512):
        x = torch.from_numpy(X[i:i + 512]).cuda().float().permute(0, 3, 1, 2) / 255.0
        e, lg = net(x)
        E.append(e.cpu().numpy())
        for a in ATTRS:
            P[a].append(F.softmax(lg[a], 1).cpu().numpy())
E = np.concatenate(E); P = {a: np.concatenate(v) for a, v in P.items()}
night = np.array([bool(m["night"]) for m in meta])
box = np.array([m["box"] for m in meta], dtype=float); bh = box[:, 3] - box[:, 1]
print(f"{len(X)} crops, night {night.sum()}")
lab = {a: np.array([vals.index(m["attrs"][a]) if m["attrs"].get(a) in vals else -1 for m in meta]) for a, vals in ATTRS.items()}
for a in ATTRS:
    ok = lab[a] >= 0
    pred = P[a].argmax(1)
    line = f"{a:9s}"
    for name, sel in (("day", ~night), ("night", night)):
        for lo, hi in ((0, 60), (60, 100), (100, 999)):
            s = ok & sel & (bh >= lo) & (bh < hi)
            line += f" {name}{lo}-{hi} {np.mean(pred[s] == lab[a][s]) if s.any() else float('nan'):.2f}({s.sum()})"
    print(line)

seed = np.array([str(m["seed"]) for m in meta]); man = np.array([m["man"] for m in meta]); step = np.array([m["step"] for m in meta])
iu = np.triu_indices(len(X), 1)
ok = (seed[iu[0]] == seed[iu[1]]) & (np.abs(step[iu[0]] - step[iu[1]]) >= 150)
a_i, b_i = iu[0][ok], iu[1][ok]
same = man[a_i] == man[b_i]
D = np.sum((E[a_i] - E[b_i]) ** 2, axis=1)


def auc(d, y):
    if y.all() or not y.any():
        return float("nan")
    r = d.argsort().argsort()
    pos = r[y]
    return 1.0 - (pos.sum() - y.sum() * (y.sum() - 1) / 2) / (y.sum() * (~y).sum())


def match(keys):
    s = np.zeros(len(a_i))
    for a in keys:
        s += np.log(np.sum(P[a][a_i] * P[a][b_i], axis=1) + 1e-4)
    return -s                      # lower = more alike, as a distance


ALL = list(ATTRS)
SHAPE = ["top", "bottom", "back", "head", "mask", "build", "gloves", "cutters"]
for name, sel in (("day", ~night[a_i] & ~night[b_i]), ("night", night[a_i] & night[b_i])):
    y = same[sel]
    out = f"{name}: pairs {sel.sum()} same {y.sum()} | look d AUC {auc(D[sel], y):.4f}"
    M = match(ALL)[sel]; Ms = match(SHAPE)[sel]
    out += f" | outfit AUC {auc(M, y):.4f} shape-only {auc(Ms, y):.4f}"
    for w in (0.1, 0.2, 0.4, 0.8):
        out += f" | d+{w}*outfit {auc(D[sel] + w * M, y):.4f}"
    print(out)
