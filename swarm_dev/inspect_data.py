import pickle, glob, sys, collections, numpy as np
for f in sorted(glob.glob("data/collect/*.pkl")):
    d = pickle.load(open(f, "rb")); r = d["result"]; fr = d["frames"]
    print(f, "night", r["night"], "frames", len(fr))
    cnt = collections.Counter()
    for x in fr:
        for (kind, ident, l, t, rr, b, inside) in x["labels"]:
            if kind == "bird": continue
            cnt[(x["image"], x["feed"], kind, inside)] += 1
    print(" ", dict(cnt))
    # sizes of thieves
    for x in fr:
        for (kind, ident, l, t, rr, b, inside) in x["labels"]:
            if kind in ("thief", "dog"):
                pass
    sizes = collections.defaultdict(list)
    for x in fr:
        for (kind, ident, l, t, rr, b, inside) in x["labels"]:
            if kind in ("thief","dog","truck"):
                sizes[(x["feed"], kind)].append((rr-l, b-t))
    for k, v in sizes.items():
        v = np.array(v); print("  size", k, "n", len(v), "median wh", np.median(v, 0), "max", v.max(0))
