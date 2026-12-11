import pickle, gzip, glob, sys, numpy as np, cv2, os
S = "/tmp/claude-0/-root-swarm/297103c5-1cab-4eaf-a276-dcaf13665f6e/scratchpad"
crops = {}
for f in sorted(glob.glob(sys.argv[1])):
    d = pickle.load(gzip.open(f, "rb")); night = d["result"]["night"]
    for x in d["frames"]:
        img = x["img"]
        if img.shape[2] == 1: img = np.repeat(img, 3, 2)
        img = img[..., ::-1]
        for (kind, ident, l, t, r, b, inside) in x["labels"]:
            if kind == "bird": continue
            cx, cy = int((l+r)/2), int((t+b)/2); R = 40
            pad = cv2.copyMakeBorder(img, R, R, R, R, cv2.BORDER_CONSTANT)
            c = pad[cy:cy+2*R, cx:cx+2*R].copy()
            c = cv2.resize(c, (160, 160), interpolation=cv2.INTER_NEAREST)
            cv2.rectangle(c, (int((l-cx+R)*2), int((t-cy+R)*2)), (int((r-cx+R)*2), int((b-cy+R)*2)), (0,0,255), 1)
            key = f"{x['feed']}_{kind}_{'night' if night else 'day'}"
            crops.setdefault(key, []).append(c)
for k, cs in crops.items():
    cs = cs[::max(1, len(cs)//12)][:12]
    row = np.concatenate(cs, 1) if len(cs) else None
    cv2.imwrite(f"{S}/v2sheet_{k}.png", row); print(k, len(cs))
