"""Draw the judge's labels (green) and the agent's reported box (red) on a dumped close-up, enlarged 2x.
  python annot.py DIR FRAME_NAME x0 y0 x1 y1 OUT"""
import sys, json, cv2, os, glob
d, name, out = sys.argv[1], sys.argv[2], sys.argv[7]
box = [float(v) for v in sys.argv[3:7]]
rows = json.load(open(glob.glob(os.path.join(d, "*_rows.json"))[0]))
row = next(r for r in rows if r["name"] == name)
img = cv2.imread(os.path.join(d, name))
img = cv2.resize(img, None, fx=2, fy=2, interpolation=cv2.INTER_CUBIC)
for l in row["labs"]:
    cv2.rectangle(img, (int(l[2] * 2), int(l[3] * 2)), (int(l[4] * 2), int(l[5] * 2)), (0, 255, 0), 1)
    cv2.putText(img, f"{l[0]}{l[1]} in={l[6]}", (int(l[2] * 2), int(l[3] * 2) - 4), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 1)
cv2.rectangle(img, (int(box[0] * 2), int(box[1] * 2)), (int(box[2] * 2), int(box[3] * 2)), (0, 0, 255), 1)
cv2.imwrite(out, img)
print(row["labs"], img.shape)
