"""Natural-mix v100 logs: finally missed men who showed (inside, >= 40 px, clear of the edge) in a close-up whose middle
man the agent confirmed (report / hold / gather), by what the middle decision was and whether the missed man was the
middle one or a side one.  Upper bound for 'report every man of a close-up' rules."""
import json, glob, os, collections, math
os.chdir("/root/swarm_dev")
seen = set(); C = {True: collections.Counter(), False: collections.Counter()}
men_any = {True: set(), False: set()}; men_side = {True: set(), False: set()}; men_mid = {True: set(), False: set()}
tot_missed = {True: 0, False: 0}
for D in ("a100", "f5_v100", "f6_v100"):
    for f in sorted(glob.glob(f"c40/{D}/*.json")):
        s = os.path.basename(f)
        if s in seen: continue
        seen.add(s)
        r = json.load(open(f))
        if r["threats"] < 1: continue
        n = r["night"]
        got = {q["who"]["thief"] for q in r["truth_reports"] if q["verdict"] == "valid" and q["who"]}
        missed = {int(k) for k, st in r["stages"].items() if int(k) not in got and sum(v for s2, v in st.items() if not s2.startswith("out:")) > 0}
        tot_missed[n] += len(missed)
        for x in r["reads"]:
            labs = [l for l in x.get("labs", []) if l[0] == "thief"]
            if len(labs) < 2: continue
            confirmed = x.get("report") or isinstance(x.get("who"), int) or x.get("gather")
            if not confirmed: continue
            kind = "report" if x.get("report") else "gather" if x.get("gather") else "hold"
            for l in labs:
                k = l[1]
                if k not in missed or not l[6]: continue
                w, h = l[4] - l[2], l[5] - l[3]
                if max(w, h) < 40 or min(l[2], l[3]) < 4 or l[4] > 636 or l[5] > 476: continue
                mid = x.get("true") == k
                C[n][(kind, "middle" if mid else "side")] += 1
                men_any[n].add((s, k))
                (men_mid if mid else men_side)[n].add((s, k))
for n in (False, True):
    print("NIGHT" if n else "DAY", "missed men total", tot_missed[n], "| in a confirmed multi-man close-up:", len(men_any[n]),
          "(as a side box:", len(men_side[n]), ", as the middle man:", len(men_mid[n]), ")")
    print("    events:", dict(C[n]))
