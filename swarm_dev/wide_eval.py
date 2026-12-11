"""Wide-frame detectors scored offline on recorded seeds, as train62.py validates them (development only).

  python wide_eval.py "data/c62_val/*.pkl.gz" colour day v19/model_day.onnx models/colour_day_f/model.onnx ...
  python wide_eval.py "data/c62_val/*.pkl.gz" thermal night v19/model_night.onnx models/thermal_g/model.onnx ...

Per threshold: thieves inside the fence found (IoU >= 0.5, body boxes of at least 40 px area) and false person
detections (overlapping no thief), summed over the frames of that feed and time of day. The agent tracks from 0.25
and asks for a close-up from 0.35; by day it reads only the lower two thirds of the colour frame (DAY_MIN_V).
"""
import glob
import gzip
import os
import pickle
import sys
from multiprocessing import Pool

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from det import decode, iou  # noqa: E402

pattern, FEED, WHEN = sys.argv[1], sys.argv[2], sys.argv[3]
MODELS = sys.argv[4:]
DAY_MIN_V = 0.33


def frames_of(path):
    with gzip.open(path, "rb") as fh:
        d = pickle.load(fh)
    if d["result"]["night"] != (WHEN == "night"):
        return []
    return [dict(img=f["img"], labels=f["labels"]) for f in d["frames"] if f["image"] == "feed" and f["feed"] == FEED]


def run(args):
    model, frames = args
    import onnxruntime as ort
    so = ort.SessionOptions()
    so.intra_op_num_threads = 1
    s = ort.InferenceSession(model, so, providers=["CPUExecutionProvider"])
    out = []
    for f in frames:
        img = f["img"].astype(np.float32) / 255.0
        x = np.ascontiguousarray(img.transpose(2, 0, 1)[None] if img.ndim == 3 else img[None, None])
        out.append(decode(s.run(None, {"x": x})[0][0], thresh=0.2))
    return out


def score(frames, dets, th):
    hit = gt = fp = 0
    for f, ds in zip(frames, dets):
        H = f["img"].shape[0]
        d0 = [d for d in ds if d[0] == 0 and d[1] >= th]
        if WHEN == "day":
            d0 = [d for d in d0 if (d[3] + d[5]) / 2.0 >= DAY_MIN_V * H]
        gts = [(l, t, r, b) for (k, _i, l, t, r, b, ins) in f["labels"] if k == "thief" and ins and (r - l) * (b - t) >= 40
               and (WHEN != "day" or (t + b) / 2.0 >= DAY_MIN_V * H)]
        used = set()
        for g in gts:
            gt += 1
            best = max(((iou(d[2:], g), j) for j, d in enumerate(d0)), default=(0, -1))
            if best[0] >= 0.5:
                hit += 1
                used.add(best[1])
        thieves = [l[2:6] for l in f["labels"] if l[0] == "thief"]
        fp += sum(1 for j, d in enumerate(d0) if j not in used and not any(iou(d[2:], g) > 0.1 for g in thieves))
    return hit, gt, fp


def main():
    files = sorted({x for p in pattern.split(",") for x in glob.glob(p)})
    with Pool(16) as pool:
        frames = [f for part in pool.map(frames_of, files) for f in part]
    print(f"{len(frames)} {FEED} frames by {WHEN} from {len(files)} seeds")
    chunks = [frames[i::16] for i in range(16)]
    for m in MODELS:
        with Pool(16) as pool:
            parts = pool.map(run, [(m, c) for c in chunks])
        dets = [None] * len(frames)
        for k, part in enumerate(parts):
            for j, d in enumerate(part):
                dets[k + 16 * j] = d
        line = f"{m:42}"
        for th in (0.25, 0.35, 0.5):
            h, g, fp = score(frames, dets, th)
            line += f"  th {th}: found {h}/{g} ({h / max(1, g):.3f}) false {fp}"
        print(line, flush=True)


if __name__ == "__main__":
    main()
