"""Score the shipped nets on day stand-off views (data/dstand_probe): python -I eval_daystand.py GLOB [THERMAL_ONNX]"""
import gzip, pickle, sys, glob, math, collections, importlib.util
import numpy as np
sys.path.insert(0, "/root/swarm_dev/v246")
import drone_agent as A
A.HERE = "/root/swarm_dev/v246"
nets = {"thermal": A.Detector("model_night200.onnx"), "colour": A.Detector("model_day.onnx"),
        "zoom7": A.Detector("model_zoom.onnx"), "zoom3": A.Detector("model_zoom.onnx")}
if len(sys.argv) > 2:
    import onnxruntime as ort
    class D2(A.Detector):
        def __init__(self, path):
            self.smap = False
            so = ort.SessionOptions(); so.intra_op_num_threads = 2
            self.session = ort.InferenceSession(path, so, providers=["CPUExecutionProvider"])
    nets["thermal"] = D2(sys.argv[2])
rows = []
for f in sorted(glob.glob(sys.argv[1])):
    try:
        d = pickle.load(gzip.open(f, "rb"))
    except Exception:
        continue
    for x in d["frames"]:
        s = x["sensor"]; img = x["img"].astype(np.float32) / 255.0
        tb = [l for l in x["labels"] if l[0] == "thief" and l[1] == x["man"]]
        if not tb:
            rows.append((s, x["range"], 0, 0.0, 0.0, 0.0, 0.0, 0)); continue
        l = tb[0]; box = l[2:6]; h = box[3] - box[1]; w = box[2] - box[0]
        dets = [dd for dd in nets[s](img) if dd[0] == 0]
        best5 = max([dd[1] for dd in dets if A._iou(dd[2:6], box) >= 0.5], default=0.0)
        best2 = max([dd[1] for dd in dets if A._iou(dd[2:6], box) >= 0.2], default=0.0)
        con = 0.0
        if s == "thermal":
            g = x["img"][:, :, 0].astype(np.float32)
            x0, y0, x1, y1 = [int(round(v)) for v in box]
            ins = g[max(y0, 0):y1, max(x0, 0):x1]
            py, px = max(4, int(h)), max(4, int(w))
            ring = g[max(y0 - py // 2, 0):y1 + py // 2, max(x0 - px, 0):x1 + px]
            if ins.size and ring.size > ins.size:
                con = float(ins.mean() - (ring.sum() - ins.sum()) / (ring.size - ins.size))
        nmen = sum(1 for q in x["labels"] if q[0] == "thief")
        rows.append((s, x["range"], 1, h, best5, best2, con, nmen))
R = np.array([(r[1], r[2], r[3], r[4], r[5], r[6], r[7]) for r in rows], dtype=float); S = np.array([r[0] for r in rows])
print("frames", len(rows))
for s in ("thermal", "colour", "zoom3", "zoom7"):
    print("==", s)
    for lo, hi in ((40, 55), (55, 70), (70, 85), (85, 100)):
        m = (S == s) & (R[:, 0] >= lo) & (R[:, 0] < hi)
        v = m & (R[:, 1] > 0)
        if not m.any(): continue
        hh = R[v, 2]
        big = v & (R[:, 2] >= (14 if s in ("thermal", "colour") else 30))
        def rec(col, thr, mask=v): return 100.0 * np.mean(R[mask, col] >= thr) if mask.any() else float("nan")
        print(f"  {lo}-{hi} m: n {m.sum():4d} in sight {100*v.sum()/m.sum():5.1f}%  height px med {np.median(hh):5.1f} (p10 {np.percentile(hh,10):.0f})"
              f" | good box (IoU .5) at 0.3/0.5/0.6/0.8: {rec(3,.3):4.0f} {rec(3,.5):4.0f} {rec(3,.6):4.0f} {rec(3,.8):4.0f} % | found (IoU .2) at 0.3: {rec(4,.3):4.0f} %"
              + (f" | contrast med {np.median(R[v,5]):+.0f}, darker {100*np.mean(R[v,5]<-8):.0f}% brighter {100*np.mean(R[v,5]>8):.0f}%" if s == "thermal" else ""))
