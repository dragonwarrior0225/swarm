"""How often a missed man (any cause) or a wrongly-held / repeated man was in the SAME close-up image as a mate, and how
many close-ups show two or more men: the room for 'report every man in the image' (v100 logs)."""
import json, glob, os, collections
os.chdir("/root/swarm_dev")
seen = set(); C = {True: collections.Counter(), False: collections.Counter()}
for d in ("a100", "f5_v100", "f6_v100", "h5_v100"):
    for f in glob.glob(f"c40/{d}/*.json"):
        s = os.path.basename(f)
        if s in seen: continue
        seen.add(s)
        r = json.load(open(f))
        if r["threats"] < 2: continue
        n = r["night"]; c = C[n]
        c["crew seeds"] += 1
        got = {q["who"]["thief"] for q in r["truth_reports"] if q["verdict"] == "valid" and q["who"]}
        missed = {int(k) for k, st in r["stages"].items() if int(k) not in got and sum(v for s2, v in st.items() if not s2.startswith("out:")) > 0}
        c["missed men"] += len(missed)
        in_any, in_rep, big_rep = set(), set(), set()
        for x in r["reads"]:
            th = [l for l in x.get("labs", []) if l[0] == "thief" and l[6]]
            if len(th) >= 2: c["close-ups with 2+ men inside"] += 1
            c["close-ups"] += 1
            for l in th:
                k = l[1]; size = max(l[4] - l[2], l[5] - l[3])
                if k in missed:
                    in_any.add(k)
                    if x.get("report"):
                        in_rep.add(k)
                        if size >= 40: big_rep.add(k)
        c["missed men in SOME close-up image"] += len(in_any)
        c["missed men in a mate's REPORT image"] += len(in_rep)
        c["  ... at >= 40 px"] += len(big_rep)
for n in (False, True):
    print("NIGHT" if n else "DAY", dict(C[n]))
