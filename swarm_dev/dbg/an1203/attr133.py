"""Attribution for a candidate with thermal-frame and multi reports (collect132 logs), against v100 on the same seeds.
  python attr133.py CAND_DIRS [night|day]
 - verdicts by report path;  - repeats: by the path of the repeat and of the man's first (valid) report, and the rule;
 - men gained / lost against v100 (valid in one, not the other), by the path that got them;
 - thermal-reported men: how many got a look later (gather_first)."""
import json, glob, os, sys, collections
os.chdir("/root/swarm_dev")
cands = sys.argv[1].split(","); when = sys.argv[2] if len(sys.argv) > 2 else None
base = {}
for b in ("a100", "f5_v100", "f6_v100", "f5e_v100", "f6e_v100", "h5_v100"):
    for f in glob.glob(f"c40/{b}/*.json"): base.setdefault(os.path.basename(f), f)
V = collections.Counter(); REP = collections.Counter(); GAIN = collections.Counter(); LOST = collections.Counter()
FA = collections.Counter(); misc = collections.Counter(); ex_rep = []; ex_lost = []
for d in cands:
    for f in sorted(glob.glob(f"c40/{d}/*.json")):
        s = os.path.basename(f)
        try: r = json.load(open(f))
        except Exception: continue
        if s not in base: continue
        if when and (when == "night") != r["night"]: continue
        b = json.load(open(base[s]))
        rp, tr = r.get("rep_paths") or [], r["truth_reports"]
        if len(rp) != len(tr): misc["count mismatch"] += 1; continue
        misc["seeds"] += 1
        paths = []; prev = None
        for (kind, zi, why, extra), q in zip(rp, tr):
            p = "thermal" if kind == "thermal" else ("extra" if zi == prev else "middle")
            prev = zi if kind != "thermal" else None
            paths.append(p)
        first = {}
        for i, q in enumerate(tr):
            V[(paths[i], q["verdict"])] += 1
            th = q["who"]["thief"] if q.get("who") else None
            if q["verdict"] == "valid": first.setdefault(th, i)
            elif q["verdict"] == "repeat":
                j = first.get(th)
                REP[(paths[i], rp[i][2], "first by " + (paths[j] if j is not None else "?"))] += 1
                if len(ex_rep) < 40: ex_rep.append((s[:8], q["t"], paths[i], rp[i][2], None if j is None else (paths[j], tr[j]["t"])))
            else:
                FA[(paths[i], q["verdict"])] += 1
        got_c = {q["who"]["thief"]: paths[i] for i, q in enumerate(tr) if q["verdict"] == "valid" and q.get("who")}
        got_b = {q["who"]["thief"] for q in b["truth_reports"] if q["verdict"] == "valid" and q.get("who")}
        for k, p in got_c.items():
            if k not in got_b: GAIN[p] += 1
        for k in got_b:
            if k not in got_c:
                LOST["all"] += 1
                if len(ex_lost) < 40: ex_lost.append((s[:8], k))
        # thermal-reported men and their looks
        gf = sum(1 for x in r["reads"] if x.get("gather_first"))
        misc["thermal reports"] += sum(1 for p in paths if p == "thermal")
        misc["thermal-reported men who got a first look later"] += gf
        misc["close-ups kept after an animal reading"] += sum(1 for x in r["reads"] if x.get("kept"))
        misc["reads: early"] += sum(1 for x in r["reads"] if x.get("early"))
        misc["reads: odd size"] += sum(1 for x in r["reads"] if x.get("odd"))
        misc["reads: no look, elsewhere"] += sum(1 for x in r["reads"] if x.get("why") == "no look, elsewhere")
        misc["reads: held by no look"] += sum(1 for x in r["reads"] if x.get("why") == "no look" and isinstance(x.get("who"), int))
        misc["reads: image veto"] += sum(1 for x in r["reads"] if x.get("image_veto") is not None)
        misc["agent errors"] += len(r.get("errors") or [])
print(dict(misc))
print("verdicts by path:")
for p in ("middle", "extra", "thermal"):
    v = {k[1]: c for k, c in V.items() if k[0] == p}
    if v: print(f"   {p:8s}", dict(sorted(v.items(), key=lambda z: -z[1])))
print("repeats (path of the repeat, its rule, the man's first report):")
for k, c in sorted(REP.items(), key=lambda z: -z[1]): print("   ", c, k)
print("men gained over v100 by path:", dict(GAIN), " men lost (v100 had them):", dict(LOST), " net:", sum(GAIN.values()) - sum(LOST.values()))
print("repeat examples:", ex_rep[:12])
