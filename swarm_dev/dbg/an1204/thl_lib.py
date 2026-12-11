"""Shared loader for the passive thermal-look logs (dbg/collect_thlook.py) and the thermal identity net (thid_train.py).
  seeds = load_all("c40/thl_v100")      -> list of Seed objects with per-track thermal looks (embedded), ledger men
                                            with their true thief, and every same-man decision of the agent.
The embeddings are cached next to the logs as SEED.emb.npy (keyed by the model file's mtime in c40/DIR/.emb_model)."""
import json, glob, os, sys
import numpy as np
import torch, torch.nn as nn, torch.nn.functional as F

ROOT = "/root/swarm_dev"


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
    def __init__(self, w=32, d=2, dim=64):
        super().__init__()
        c = [w, w * 2, w * 4, w * 8]
        self.stem = nn.Sequential(nn.Conv2d(1, c[0], 3, 1, 1, bias=False), nn.BatchNorm2d(c[0]), nn.ReLU(True))
        self.s1 = nn.Sequential(Block(c[0], c[0], 2), *[Block(c[0], c[0], 1) for _ in range(d - 1)])
        self.s2 = nn.Sequential(Block(c[0], c[1], 2), *[Block(c[1], c[1], 1) for _ in range(d - 1)])
        self.s3 = nn.Sequential(Block(c[1], c[2], 2), *[Block(c[2], c[2], 1) for _ in range(d - 1)])
        self.s4 = nn.Sequential(Block(c[2], c[3], 2), *[Block(c[3], c[3], 1) for _ in range(d - 1)])
        self.fc = nn.Linear(c[3], dim); self.bn = nn.BatchNorm1d(dim)

    def forward(self, x):
        f = self.s4(self.s3(self.s2(self.s1(self.stem(x - 0.5))))).mean(dim=(2, 3))
        return F.normalize(self.bn(self.fc(f)), dim=1)


_model = {}


def model(path=f"{ROOT}/models/thid_a/full.pt", width=32):
    if path not in _model:
        sd = torch.load(path, map_location="cpu")
        sd = {k[4:]: v for k, v in sd.items() if k.startswith("emb.")}
        m = Emb(width, 2, sd["fc.weight"].shape[0]); m.load_state_dict(sd); m.eval().cuda()
        _model[path] = m
    return _model[path]


def embed(crops, path=f"{ROOT}/models/thid_a/full.pt", width=32):
    if not len(crops):
        return np.zeros((0, 64), np.float32)
    m = model(path, width)
    out = []
    with torch.no_grad():
        for i in range(0, len(crops), 2048):
            x = torch.from_numpy(crops[i:i + 2048].astype(np.float32)[:, None] / 255.0).cuda()
            out.append(m(x).cpu().numpy())
    return np.concatenate(out)


class Seed:
    pass


def load_seed(f, emb_path=f"{ROOT}/models/thid_a/full.pt", width=32, cache=True):
    r = json.load(open(f))
    tag = os.path.basename(emb_path.rstrip("/").rsplit("/", 2)[-2]) if "/" in emb_path else "m"
    ef = f[:-5] + f".{tag}.npy"
    E = None
    if cache and os.path.exists(ef) and os.path.getmtime(ef) > os.path.getmtime(emb_path):
        E = np.load(ef)
    if E is None or len(E) != len(r["tlooks"]):
        z = np.load(f[:-5] + ".npz")["crops"]
        if len(z) != len(r["tlooks"]):
            return None
        E = embed(z, emb_path, width)
        if cache:
            np.save(ef, E)
    s = Seed()
    s.seed, s.r, s.E = str(r["seed"]), r, E
    L = r["tlooks"]
    s.trk = np.array([x[0] for x in L], dtype=int); s.n = np.array([x[2] for x in L], dtype=int)
    s.size = np.array([max(x[3], x[4]) for x in L], dtype=float); s.score = np.array([x[5] for x in L], dtype=float)
    s.kind = np.array([x[6] or "" for x in L], dtype=object)
    s.who = np.array([x[7] if (x[6] == "thief" and x[8] >= 0.3) else -1 for x in L], dtype=int)
    s.by_track = {}
    for i, t in enumerate(s.trk):
        s.by_track.setdefault(int(t), []).append(i)
    # ledger men: opened by the read with new_man == k
    s.men = {}
    s.dec = []
    for x in r["reads"]:
        if x.get("new_man") is not None:
            s.men[int(x["new_man"])] = dict(n=x["n"], true=x["true"] if isinstance(x["true"], int) else None, raw=x["true"], track=x["track"], t=x["t"])
        if "who" in x:
            s.dec.append(x)
    # judged reports, in press order: report i <-> ledger man i (v100 opens one man per report)
    s.reports = r.get("truth_reports", [])
    for k, m in s.men.items():
        if k < len(s.reports):
            m["verdict"] = s.reports[k]["verdict"]
            w = s.reports[k].get("who") or {}
            m["judge"] = w.get("thief") if isinstance(w, dict) else None
    s.missed_men = None
    return s


def load_all(d, limit=None, **kw):
    out = []
    files = sorted(glob.glob(f"{ROOT}/{d}/*.json") if not d.startswith("/") else glob.glob(f"{d}/*.json"))
    for f in files[:limit]:
        try:
            s = load_seed(f, **kw)
        except Exception as e:  # noqa: BLE001 - a file still being written
            print("skip", os.path.basename(f)[:12], repr(e)[:80], file=sys.stderr); s = None
        if s is not None:
            out.append(s)
    return out


def looks(s, tracks, n_lo, n_hi, min_px=26, last=None, min_score=0.0):
    """Row indices of thermal looks of the given tracks with n_lo < n <= n_hi, longer side >= min_px (latest `last`)."""
    ix = [i for t in tracks for i in s.by_track.get(int(t), []) if n_lo < s.n[i] <= n_hi and s.size[i] >= min_px and s.score[i] >= min_score]
    ix.sort(key=lambda i: s.n[i])
    return ix[-last:] if last else ix


def proto(s, ix):
    if not ix:
        return None
    p = s.E[ix].mean(0)
    return p / max(1e-9, float(np.linalg.norm(p)))


def dist(a, b):
    return None if a is None or b is None else float(2.0 - 2.0 * float(a @ b))


def auc_of(a, b):
    """P(value of a < value of b): a = same-man distances, b = other-man distances."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    if not len(a) or not len(b):
        return float("nan")
    allv = np.concatenate([a, b]); rk = allv.argsort().argsort().astype(float)
    # ties: average ranks
    order = np.argsort(allv, kind="mergesort"); sv = allv[order]
    ranks = np.empty(len(allv)); i = 0
    while i < len(sv):
        j = i
        while j + 1 < len(sv) and sv[j + 1] == sv[i]:
            j += 1
        ranks[order[i:j + 1]] = (i + j) / 2.0
        i = j + 1
    return float((ranks[len(a):].sum() - len(b) * (len(b) - 1) / 2.0) / (len(a) * len(b)))
