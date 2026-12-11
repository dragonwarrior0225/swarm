"""The close-up net on RECORDED night close-ups, by moon light: the agent's decision per close-up with a centred thief.
  python zoom_by_lux.py MODEL_ONNX DATA_GLOBS [THR]        (e.g. models/zoom_h/model.onnx "data/c62/*.pkl.gz,data/c62_val/*.pkl.gz")
Writes nothing; prints hit rates by lux class and thief size."""
import sys, glob, gzip, pickle, math, collections, os
sys.path.insert(0, "/root/swarm_dev"); sys.path.insert(0, "/root/swarm")
import numpy as np
os.chdir("/root/swarm_dev")
from swarm.challenge_families.solar_patrol import camera, park, wind
import importlib.util
spec = importlib.util.spec_from_file_location("ag100", "/root/swarm_dev/v100/drone_agent.py")
ag = importlib.util.module_from_spec(spec); spec.loader.exec_module(ag)
model, pats = sys.argv[1], sys.argv[2]
THR = float(sys.argv[3]) if len(sys.argv) > 3 else 0.6
det = ag.Detector(os.path.abspath(model)) if "Detector" in dir(ag) else None
print("detector", type(det).__name__, "session", getattr(det, "session", None) is not None)
def lux_of(s):
    sun = wind.seeded_sun(int(s), park.NIGHT_SHARE)
    return float(camera.moon_lux(sun)) if sun.night else None
def lc(v):
    return "dark" if v < 0.0111 else "dim" if v < 0.0226 else "moonlit"
def iou(a, b):
    l, t, r, bb = max(a[0], b[0]), max(a[1], b[1]), min(a[2], b[2]), min(a[3], b[3])
    i = max(0.0, r - l) * max(0.0, bb - t)
    u = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - i
    return i / u if u > 0 else 0.0
files = sorted({f for p in pats.split(",") for f in glob.glob(p)})
st = collections.defaultdict(lambda: collections.Counter()); bysize = collections.defaultdict(lambda: collections.Counter())
nseed = collections.Counter(); means = collections.defaultdict(list)
for f in files:
    with gzip.open(f, "rb") as fh:
        d = pickle.load(fh)
    if not d["result"]["night"]:
        continue
    v = lux_of(d["result"]["seed"])
    if v is None:
        continue
    c = lc(v); nseed[c] += 1
    for x in d["frames"]:
        if x["image"] != "zoom":
            continue
        img = np.asarray(x["img"])
        if img.dtype == np.uint8:
            img = img.astype(np.float32) / 255.0
        H, W = img.shape[:2]
        tb = [(l, t, r, b) for (k, _i, l, t, r, b, _in) in x["labels"] if k == "thief"]
        cen = [g for g in tb if math.hypot((g[0] + g[2]) / 2 - W / 2, (g[1] + g[3]) / 2 - H / 2) < 0.25 * W and (g[3] - g[1]) >= 12]
        st[c]["frames"] += 1
        dets = det(img)
        near = [q for q in dets if math.hypot((q[2] + q[4]) / 2 - W / 2, (q[3] + q[5]) / 2 - H / 2) < 0.25 * W]
        best = max(near, key=lambda q: q[1]) if near else None
        person = max((q for q in near if q[0] == 0), key=lambda q: q[1], default=None)
        report = person is not None and best is not None and best[0] == 0 and person[1] >= THR
        if cen:
            g = min(cen, key=lambda g: math.hypot((g[0] + g[2]) / 2 - W / 2, (g[1] + g[3]) / 2 - H / 2))
            size = max(g[2] - g[0], g[3] - g[1])
            sb = "0-60" if size < 60 else "60-100" if size < 100 else "100-150" if size < 150 else "150-220" if size < 220 else "220+"
            st[c]["centred"] += 1; bysize[c][(sb, "n")] += 1
            means[c].append(float(img.mean()))
            hit = report and any(iou(person[2:], q) >= 0.5 for q in tb)
            st[c]["hit"] += int(hit); bysize[c][(sb, "hit")] += int(hit)
            if not hit:
                kind = "bad box" if report else ("read as dog" if best is not None and best[0] != 0 and best[1] >= 0.4 else "person under threshold" if person is not None and person[1] >= 0.2 else "nothing")
                st[c]["miss: " + kind] += 1
        elif report:
            st[c]["report without a centred thief"] += 1
for c in ("dark", "dim", "moonlit"):
    s = st[c]
    if not s["centred"]:
        continue
    print(f"\n{c}: seeds {nseed[c]}, close-ups {s['frames']}, with a centred thief {s['centred']}: read {s['hit']} ({s['hit'] / s['centred']:.3f})  frame mean brightness {np.mean(means[c]):.3f}")
    print("   " + "  ".join(f"{k} {v}" for k, v in sorted(s.items()) if k.startswith("miss") or k.startswith("report")))
    print("   by thief size: " + "  ".join(f"{sb}: {bysize[c][(sb, 'hit')]}/{bysize[c][(sb, 'n')]} ({bysize[c][(sb, 'hit')] / max(1, bysize[c][(sb, 'n')]):.2f})" for sb in ("0-60", "60-100", "100-150", "150-220", "220+")))
