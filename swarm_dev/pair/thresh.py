"""Pairwise logits on held-out same-man vs crew-mate pairs (GPU), for choosing veto / confirm thresholds."""
import glob, json, zlib, random
import numpy as np, cv2, torch, torch.nn as nn, torch.nn.functional as F
src = open("/root/swarm_dev/pair/train_pair2.py").read()
ns = {"nn": nn, "torch": torch, "F": F}
exec(src[src.index("class Block(nn.Module):"):src.index("net = Pair(args.width)")], ns)
net = ns["Pair"](32); net.load_state_dict(torch.load("/root/swarm_dev/models/pair_b/best.pt", map_location="cpu")); net = net.cuda().eval()
X, meta = [], []
for f in sorted({f for p in "crops/hr5/*.npz,crops/tr/*.npz,crops/tr2/*.npz,crops/tr3/*.npz,crops/tr4/*.npz,crops/gen/*.npz".split(",") for f in glob.glob("/root/swarm_dev/" + p)}):
    try:
        d = np.load(f); m = json.loads(str(d["meta"]))
    except Exception:
        continue
    if not len(m) or zlib.crc32(str(m[0]["seed"]).encode()) % 7 != 0: continue
    c = d["crops"]
    if c.shape[1] != 128: c = np.stack([cv2.resize(x, (64, 128), interpolation=cv2.INTER_AREA) for x in c])
    X.append(c); meta.extend(m)
X = np.concatenate(X)
seed = np.array([str(m["seed"]) for m in meta]); man = np.array([m["man"] for m in meta]); night = np.array([bool(m["night"]) for m in meta]); step = np.array([m["step"] for m in meta])
src_ = np.array([str(m.get("src", "")) for m in meta])
ids, by_seed = {}, {}
for i in range(len(X)): ids.setdefault((seed[i], man[i]), []).append(i)
for k in ids: by_seed.setdefault(k[0], []).append(k)
rng = random.Random(1); P = []
for k, v in ids.items():
    mates = [m for m in by_seed[k[0]] if m != k]
    for i in v:
        for j in v:
            if i < j and abs(step[i] - step[j]) >= 30 and rng.random() < 0.3: P.append((i, j, 1))
        for m in mates:
            for j in ids[m]:
                if i < j and rng.random() < 0.3: P.append((i, j, 0))
A = np.array([p[0] for p in P]); B = np.array([p[1] for p in P]); Y = np.array([p[2] for p in P]); N = night[A]
Xg = torch.from_numpy(X).cuda()
out = []
with torch.no_grad():
    for s in range(0, len(P), 1024):
        a = Xg[torch.as_tensor(A[s:s + 1024], device="cuda")].permute(0, 3, 1, 2).float() / 255.0
        b = Xg[torch.as_tensor(B[s:s + 1024], device="cuda")].permute(0, 3, 1, 2).float() / 255.0
        out.append(net(a, b).cpu().numpy())
L = np.concatenate(out)
np.savez("/root/swarm_dev/models/pair_b/val_logits.npz", L=L, Y=Y, N=N)
for nm, m in (("day", ~N), ("night", N)):
    same, mate = L[m & (Y == 1)], L[m & (Y == 0)]
    print(nm, "same", len(same), "mates", len(mate))
    for t in (-8, -6, -5, -4, -3, -2):
        print(f"   veto  logit < {t:3d}: same-man pairs below {np.mean(same < t):.4f} | mates below {np.mean(mate < t):.3f}")
    for t in (2, 3, 4, 5, 6, 8):
        print(f"   confirm logit > {t:3d}: mates above {np.mean(mate > t):.4f} | same-man above {np.mean(same > t):.3f}")
# the hard mates: those the agent's current re-ID net puts closer than most true pairs
emb_net = ns["Emb"](32); emb_net.load_state_dict(torch.load("/root/swarm_dev/models/reid_g2/reid.pt", map_location="cpu")); emb_net = emb_net.cuda().eval()
E = []
with torch.no_grad():
    for s in range(0, len(X), 1024):
        x = Xg[s:s + 1024].permute(0, 3, 1, 2).float() / 255.0
        E.append(F.normalize(emb_net.bn(emb_net.fc(emb_net.maps(x).mean(dim=(2, 3)))), dim=1).cpu().numpy())
E = np.concatenate(E)
cos = np.sum(E[A] * E[B], 1)
for nm, m in (("day", ~N), ("night", N)):
    same_cos = cos[m & (Y == 1)]
    for pct in (50, 25, 10):
        thr = np.percentile(same_cos, pct)          # mates more alike to the re-ID net than (100-pct)% of true pairs
        hard = m & (Y == 0) & (cos > thr)
        print(f"{nm}: mates with re-ID cosine above the {pct}th pct of true pairs: {hard.sum()} | pairwise logit < -6: {np.mean(L[hard] < -6):.3f}, < -4: {np.mean(L[hard] < -4):.3f}")
    print(f"{nm}: re-ID cosine AUC on these pairs:", round(float(((lambda s, y: (np.argsort(np.argsort(s))[y == 1].sum() - (y == 1).sum() * ((y == 1).sum() - 1) / 2) / ((y == 1).sum() * (y == 0).sum()))(cos[m], Y[m]))), 4))
