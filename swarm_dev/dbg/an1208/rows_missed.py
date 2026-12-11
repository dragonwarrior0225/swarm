"""What stopped a report on the frames where a missed crew man was well detected (replay rows of dbg/an1207/replay_id.py
with RP_ROWS=1).   python3 dbg/an1208/rows_missed.py RP.json
Report quality = man class, score >= 0.8, box >= 20 px, IoU >= 0.5 with the man's judge box."""
import json, sys, collections
import numpy as np
WHYS = ["None", "score", "small", "edge", "hits", "dog", "short", "big", "fence", "dock", "height", "crowded", "mixed", "held", "wait"]
f = sys.argv[1]
res = json.load(open(f))
R = np.load(f + ".rows.npy")
missed = {}
for i, x in enumerate(res):
    if x["cls"] == "empty" or x["threats"] < 2:
        continue
    miss = set(range(x["threats"])) - set(x["valid"])
    if miss:
        missed[i] = miss
good = (R[:, 2] == 0) & (R[:, 3] >= 0.8) & (R[:, 5] >= 20) & (R[:, 25] >= 0.5) & (R[:, 22] == 1) & (R[:, 24] == 1)
sel = np.array([bool(g) and int(r[0]) in missed and int(r[23]) in missed[int(r[0])] for r, g in zip(R, good)])
S = R[sel]
print(f"report-quality frames of missed crew men: {len(S)} (men with any: {len({(int(r[0]), int(r[23])) for r in S})} of {sum(len(v) for v in missed.values())})")
c = collections.Counter()
per_man = collections.defaultdict(collections.Counter)
for r in S:
    key = "taken (reported track)" if r[20] == 1 else WHYS[int(r[21])] if 0 <= int(r[21]) < len(WHYS) else "other"
    if key == "None":
        key = "queued, not pressed"
    c[key] += 1
    per_man[(int(r[0]), int(r[23]))][key] += 1
print("   by reason (frames):", dict(c.most_common()))
m = collections.Counter(max(v, key=v.get) for v in per_man.values())
print("   by main reason (men):", dict(m.most_common()))
st = collections.Counter(("lighthouse", "loop", "other")[int(r[28])] for r in S)
print("   by stage:", dict(st))
print("   detail (man: frames by reason, stage):")
for (i, k), v in sorted(per_man.items(), key=lambda kv: -sum(kv[1].values())):
    x = res[i]
    print(f"      {x['seed'][:10]} crew {x['threats']} man {k} {x['cls']}: {dict(v.most_common())}")
