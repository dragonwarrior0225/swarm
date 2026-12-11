"""Draw the no_object report close-ups of the ns100 reruns: zoom box (yellow), refined box sent (red), true thief boxes (green)."""
import json, glob, os, sys
import numpy as np, cv2
out = "/tmp/claude-0/-workspace/744727d2-6cd3-4ff2-b757-b358276d31e1/scratchpad/bad"
os.makedirs(out, exist_ok=True)
tiles = []
for f in sorted(glob.glob("/root/swarm_dev/c40/ns100/*.json")):
    r = json.load(open(f)); z = np.load(f.replace(".json", ".shots.npz"))
    idx = list(z["idx"]); reps = [i for i, x in enumerate(r["reads"]) if x.get("report")]
    for i, v in zip(reps, r["verdicts"]):
        if v != "no_object" or i not in idx: continue
        x = r["reads"][i]; img = cv2.cvtColor(z["img"][idx.index(i)], cv2.COLOR_RGB2BGR).copy()
        def rect(b, c, t=1):
            cv2.rectangle(img, (int(b[0]), int(b[1])), (int(b[2]), int(b[3])), c, t)
        rect(x["box"], (0, 255, 255))
        if x.get("refined"): rect(x["ref"][0], (0, 0, 255), 2)
        for l in x.get("labs", []):
            rect(l[2:6], (0, 255, 0) if l[0] == "thief" else (255, 0, 0))
        cv2.putText(img, f"{'N' if r['night'] else 'D'} p{x['p']:.2f} d{x['dep']:.0f} q{x['ref'][1]:.2f}", (5, 20), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
        # crop around the boxes
        bs = [x["box"]] + [l[2:6] for l in x.get("labs", []) if l[0] == "thief"]
        x0 = max(0, int(min(b[0] for b in bs)) - 60); y0 = max(0, int(min(b[1] for b in bs)) - 60)
        x1 = min(640, int(max(b[2] for b in bs)) + 60); y1 = min(480, int(max(b[3] for b in bs)) + 60)
        crop = img[y0:y1, x0:x1]
        s = 240 / max(crop.shape[:2]); crop = cv2.resize(crop, (int(crop.shape[1] * s), int(crop.shape[0] * s)))
        tile = np.zeros((240, 240, 3), np.uint8); tile[:crop.shape[0], :crop.shape[1]] = crop
        cv2.putText(tile, f"{'N' if r['night'] else 'D'} p{x['p']:.2f} d{x['dep']:.0f}", (3, 14), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (255, 255, 255), 1)
        tiles.append(tile)
print(len(tiles))
for g in range(0, len(tiles), 12):
    grid = tiles[g:g + 12]
    while len(grid) < 12: grid.append(np.zeros((240, 240, 3), np.uint8))
    rows = [np.hstack(grid[i:i + 4]) for i in range(0, 12, 4)]
    cv2.imwrite(f"{out}/grid{g // 12}.png", np.vstack(rows))
