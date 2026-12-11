"""Per man of the fresh v223 theft nights: first frame, report, entry, hearing, drone stage.  python3 dbg/an1208/crew_story.py [MINCREW]"""
import json, glob, os, sys, collections
import numpy as np
os.chdir("/root/swarm_dev")
MINC = int(sys.argv[1]) if len(sys.argv) > 1 else 3
plan = json.load(open("c40/confirm223.json"))
seeds = plan["stage1_theft"] + plan["stage2_theft"]
men = []
for s in seeds:
    r = json.load(open(f"c40/k223_t/{s}.json"))
    n = int(r["threats"])
    if n < MINC:
        continue
    dark = json.load(open(f"c40/k215_t/{s}.json")).get("mode") == "night"
    stage_at = {}
    for fr in r["nframes"]:
        stage_at[round(fr["t"], 1)] = fr["stage"]
    ft = sorted(stage_at)
    def dstage(t):
        if not ft:
            return "?"
        i = int(np.searchsorted(ft, t)); i = min(max(i, 0), len(ft) - 1)
        return stage_at[ft[i]]
    first = {}
    nvis = collections.Counter()
    for fr in r["tframes"]:
        for l in fr["labs"]:
            if l[0] == "thief" and l[6]:
                k = l[1]
                h = l[5] - l[3] if len(l) > 5 else 0
                nvis[k] += 1
                first.setdefault(k, (fr["t"], h))
    rep = collections.defaultdict(list)
    for q in r["truth_reports"]:
        w = (q.get("who") or {}).get("thief")
        rep[w].append((q["t"], q["verdict"]))
    inside = {}
    for row in r["timeline"]:
        for k, m in enumerate(row[2:]):
            if m is not None and m[3] and k not in inside:
                inside[k] = row[0]
    for k in range(n):
        h = r["hear"].get(str(k), {})
        fh = h.get("first_hear") or {}
        reps = rep.get(k, [])
        valid = [t for t, v in reps if v == "valid"]
        men.append(dict(seed=s[:10], n=n, k=k, dark=dark, first=first.get(k, (None, 0))[0], nvis=nvis[k], ent=inside.get(k),
                        heard=fh.get("t"), react=fh.get("reaction"), rep=min(valid) if valid else None, nrep=len(reps),
                        dup=sum(1 for t, v in reps if v == "repeat"), st_first=dstage(first[k][0]) if k in first else None,
                        st_rep=dstage(min(valid)) if valid else None, st_heard=fh.get("stage")))
M = men
print(f"men in crews >= {MINC}: {len(M)} on {len({m['seed'] for m in M})} nights | missed {sum(m['rep'] is None for m in M)} | repeats {sum(m['dup'] for m in M)}")
def tab(key, sel=None):
    c = collections.Counter(); cm = collections.Counter()
    for m in M:
        v = key(m); c[v] += 1; cm[v] += m["rep"] is None
    print("   ", ", ".join(f"{v}: {cm[v]}/{c[v]}" for v in sorted(c, key=lambda x: -c[x])))
print("missed/all by drone stage at first sight:"); tab(lambda m: m["st_first"])
print("missed/all by stage of the man when he first heard the drone:"); tab(lambda m: m["st_heard"])
print("missed/all by reaction:"); tab(lambda m: m["react"])
print("missed/all by heard before first sight:"); tab(lambda m: None if m["heard"] is None or m["first"] is None else m["heard"] < m["first"])
print("missed/all by man index in crew:"); tab(lambda m: m["k"])
print("reported men: drone stage at report:"); print("   ", collections.Counter(m["st_rep"] for m in M if m["rep"] is not None))
print("missed men detail:")
for m in M:
    if m["rep"] is None:
        print(f"   {m['seed']} crew {m['n']} man {m['k']} {'dark' if m['dark'] else 'moon'} | first seen {m['first']} ({m['st_first']}) frames {m['nvis']} | inside at {m['ent']} | heard {m['heard']} as {m['st_heard']} -> {m['react']} | dup {m['dup']}")
