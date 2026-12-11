"""Pairwise same-man verification on close-up crops: two crops (128x64) through a shared backbone into 8x4 feature
maps, compared region by region (concat, |a-b|, a*b) -> P(same). Trained on the same man >= 3 s apart vs his crew
mates (the agent's hard case) plus other-seed men; validated on held-out seeds against the current re-ID embedding.
  python pair/train_pair.py --out models/pair_a [--epochs 12]"""
import argparse, glob, json, os, time, zlib, math, random
import numpy as np, cv2, torch, torch.nn as nn, torch.nn.functional as F
ap = argparse.ArgumentParser()
ap.add_argument("--out", required=True); ap.add_argument("--epochs", type=int, default=12)
ap.add_argument("--pairs", type=int, default=60000, help="training pairs per epoch")
ap.add_argument("--init", default=""); ap.add_argument("--bs", type=int, default=128); ap.add_argument("--lr", type=float, default=1e-3); ap.add_argument("--width", type=int, default=32)
ap.add_argument("--crops", default="crops/hr5/*.npz,crops/tr/*.npz,crops/tr2/*.npz,crops/tr3/*.npz,crops/tr4/*.npz,crops/gen/*.npz")
args = ap.parse_args()
os.makedirs(args.out, exist_ok=True)
random.seed(0); np.random.seed(0); torch.manual_seed(0)
dev = "cuda"
H, W = 128, 64
t0 = time.time()
X, meta = [], []
for f in sorted({f for p in args.crops.split(",") for f in glob.glob("/root/swarm_dev/" + p)}):
    try:
        d = np.load(f); m = json.loads(str(d["meta"]))
    except Exception:
        continue
    if not len(m): continue
    c = d["crops"]
    if c.shape[1] != H:
        c = np.stack([cv2.resize(x, (W, H), interpolation=cv2.INTER_AREA) for x in c])
    X.append(c); meta.extend(m)
X = np.concatenate(X)
seed = np.array([str(m["seed"]) for m in meta]); man = np.array([m["man"] for m in meta]); night = np.array([bool(m["night"]) for m in meta])
step = np.array([m["step"] for m in meta]); src = np.array([m.get("src", "") for m in meta])
val = np.array([zlib.crc32(s.encode()) % 7 == 0 for s in seed])
print(f"crops {len(X)} (val {val.sum()}, night {night.sum()}) from {len(set(seed))} seeds in {time.time() - t0:.0f}s", flush=True)
def groups(sel):
    ids, by_seed = {}, {}
    for i in np.flatnonzero(sel):
        ids.setdefault((seed[i], man[i]), []).append(i)
    for k in ids: by_seed.setdefault(k[0], []).append(k)
    return ids, by_seed
tr_ids, tr_by_seed = groups(~val)
tr_keys = [k for k, v in tr_ids.items() if len(v) >= 2]
crew_keys = [k for k in tr_keys if len(tr_by_seed[k[0]]) >= 2]
print(f"train identities {len(tr_keys)} ({len(crew_keys)} with mates)", flush=True)
def sample_pairs(n):
    A, B, Y = [], [], []
    for _ in range(n):
        r = random.random()
        k = random.choice(crew_keys if r < 0.85 else tr_keys)
        a = random.choice(tr_ids[k])
        if random.random() < 0.5:
            far = [i for i in tr_ids[k] if abs(step[i] - step[a]) >= 30 and i != a] or [i for i in tr_ids[k] if i != a]
            b = random.choice(far); y = 1
        else:
            mates = [m for m in tr_by_seed[k[0]] if m != k]
            if mates and random.random() < 0.85:
                b = random.choice(tr_ids[random.choice(mates)])
            else:
                b = random.choice(tr_ids[random.choice(tr_keys)])
            y = 0
        A.append(a); B.append(b); Y.append(y)
    return np.array(A), np.array(B), np.array(Y, dtype=np.float32)
# validation pairs: same man >= 3 s apart vs crew mates, held-out seeds (as reid72's val)
va_ids, va_by_seed = groups(val)
VA, VB, VY, VN = [], [], [], []
rng = random.Random(1)
for k, v in va_ids.items():
    mates = [m for m in va_by_seed[k[0]] if m != k]
    for i in v:
        for j in v:
            if i < j and abs(step[i] - step[j]) >= 30 and rng.random() < 0.3:
                VA.append(i); VB.append(j); VY.append(1); VN.append(night[i])
        for m in mates:
            for j in va_ids[m]:
                if i < j and rng.random() < 0.3:
                    VA.append(i); VB.append(j); VY.append(0); VN.append(night[i])
VA, VB, VY, VN = map(np.array, (VA, VB, VY, VN))
print(f"val pairs {len(VY)} (same {int(VY.sum())}, night {int(VN.sum())})", flush=True)
def auc(score, y):
    order = np.argsort(score); r = np.empty(len(score)); r[order] = np.arange(1, len(score) + 1)
    pos = y == 1; n1, n0 = pos.sum(), (~pos).sum()
    return float((r[pos].sum() - n1 * (n1 + 1) / 2) / max(1, n1 * n0))
# baseline: the agent's current re-ID embedding
import onnxruntime as ort
base = ort.InferenceSession("/root/swarm_dev/pkg/v98b/model_reid.onnx", providers=["CPUExecutionProvider"])
used = np.unique(np.concatenate([VA, VB]))
emb = {}
for i in range(0, len(used), 256):
    idx = used[i:i + 256]
    x = X[idx].astype(np.float32).transpose(0, 3, 1, 2) / 255.0
    e = np.concatenate([base.run(None, {"x": x[j:j + 1]})[0] for j in range(len(idx))])
    for a, v in zip(idx, e): emb[int(a)] = v / max(1e-6, np.linalg.norm(v))
bs = np.array([float(emb[int(a)] @ emb[int(b)]) for a, b in zip(VA, VB)])
for nm, s in (("day", ~VN), ("night", VN)):
    print(f"baseline re-ID cosine AUC {nm}: {auc(bs[s], VY[s]):.4f}", flush=True)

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
    """reid72's embedding net (the agent's model_reid.onnx is this at width 32)."""
    def __init__(self, width=32, dim=128, depth=2):
        super().__init__()
        c = [width, width * 2, width * 4, width * 8]
        self.stem = nn.Sequential(nn.Conv2d(3, c[0], 3, 2, 1, bias=False), nn.BatchNorm2d(c[0]), nn.ReLU(True))
        self.s1 = nn.Sequential(Block(c[0], c[0], 1), *[Block(c[0], c[0], 1) for _ in range(depth - 1)])
        self.s2 = nn.Sequential(Block(c[0], c[1], 2), *[Block(c[1], c[1], 1) for _ in range(depth - 1)])
        self.s3 = nn.Sequential(Block(c[1], c[2], 2), *[Block(c[2], c[2], 1) for _ in range(depth - 1)])
        self.s4 = nn.Sequential(Block(c[2], c[3], 2), *[Block(c[3], c[3], 1) for _ in range(depth - 1)])
        self.fc = nn.Linear(c[3], dim)
        self.bn = nn.BatchNorm1d(dim)
    def maps(self, x):
        return self.s4(self.s3(self.s2(self.s1(self.stem(x - 0.5)))))
class Pair(nn.Module):
    """Both crops through the re-ID net: its embedding cosine plus a learned region-by-region comparison of the
    8x4 maps it pools from."""
    def __init__(self, width):
        super().__init__()
        self.e = Emb(width)
        c = 8 * width
        self.h = nn.Sequential(nn.Conv2d(4 * c, c, 1), nn.BatchNorm2d(c), nn.ReLU(inplace=True),
                               nn.Conv2d(c, c // 2, 3, 1, 1), nn.BatchNorm2d(c // 2), nn.ReLU(inplace=True), nn.AdaptiveMaxPool2d(1))
        self.o = nn.Linear(c // 2 + 1, 1)
        self.scale = nn.Parameter(torch.tensor(8.0))
    def forward(self, a, b):
        ma, mb = self.e.maps(a), self.e.maps(b)
        ea = F.normalize(self.e.bn(self.e.fc(ma.mean(dim=(2, 3)))), dim=1)
        eb = F.normalize(self.e.bn(self.e.fc(mb.mean(dim=(2, 3)))), dim=1)
        cos = (ea * eb).sum(1, keepdim=True)
        z = self.h(torch.cat([ma + mb, (ma - mb).abs(), ma * mb, torch.maximum(ma, mb)], 1)).flatten(1)
        return self.o(torch.cat([z, cos * self.scale], 1))[:, 0]
net = Pair(args.width).to(dev)
if args.init:
    sd = torch.load(args.init, map_location=dev)
    print("init from", args.init, net.e.load_state_dict(sd, strict=True), flush=True)
opt = torch.optim.AdamW([{"params": net.e.parameters(), "lr": args.lr * 0.15}, {"params": list(net.h.parameters()) + list(net.o.parameters()) + [net.scale], "lr": args.lr}],
                        lr=args.lr, weight_decay=2e-4)
steps = args.epochs * math.ceil(args.pairs / args.bs)
sched = torch.optim.lr_scheduler.OneCycleLR(opt, max_lr=[args.lr * 0.15, args.lr], total_steps=steps, pct_start=0.1)
Xg = torch.from_numpy(X).to(dev)    # uint8, resident on the GPU (2.5 GB)
def batch_imgs(idx, aug):
    x = Xg[torch.as_tensor(np.asarray(idx), device=dev)].permute(0, 3, 1, 2).float() / 255.0
    if aug:
        x = (x * torch.empty(len(idx), 1, 1, 1, device=dev).uniform_(0.7, 1.4) + torch.empty(len(idx), 1, 1, 1, device=dev).uniform_(-0.06, 0.06)).clamp(0, 1)
        flip = torch.rand(len(idx), device=dev) < 0.5; x[flip] = x[flip].flip(3)
    return x
def evaluate():
    net.eval(); out = []
    with torch.no_grad():
        for i in range(0, len(VY), 512):
            out.append(net(batch_imgs(VA[i:i + 512], False), batch_imgs(VB[i:i + 512], False)).float().cpu().numpy())
    net.train(); s = np.concatenate(out)
    return {nm: round(auc(s[m], VY[m]), 4) for nm, m in (("day", ~VN), ("night", VN))}
best = -1
for ep in range(args.epochs):
    A, B, Y = sample_pairs(args.pairs)
    Yt = torch.from_numpy(Y).to(dev)
    for i in range(0, len(Y), args.bs):
        a = batch_imgs(A[i:i + args.bs], True); b = batch_imgs(B[i:i + args.bs], True)
        if random.random() < 0.5: a, b = b, a
        loss = F.binary_cross_entropy_with_logits(net(a, b), Yt[i:i + args.bs])
        opt.zero_grad(); loss.backward(); opt.step(); sched.step()
    res = evaluate(); score = res["day"] + res["night"]
    tag = ""
    if score > best:
        best = score; tag = " new best"; torch.save(net.state_dict(), f"{args.out}/best.pt")
    print(f"ep {ep} {time.time() - t0:.0f}s loss {loss.item():.4f} val AUC {res}{tag}", flush=True)
net.load_state_dict(torch.load(f"{args.out}/best.pt")); net.eval().cpu()
torch.onnx.export(net, (torch.zeros(1, 3, H, W), torch.zeros(1, 3, H, W)), f"{args.out}/pair.onnx", input_names=["a", "b"], output_names=["logit"], opset_version=17, dynamo=False)
print("exported", flush=True)
