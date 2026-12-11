"""Day identity decisions with truth, from logged flights: python3 dbg/an1209d/hold_feats.py OUT.json DIR [DIR...]
One row per close-up identity decision on a real thief inside: seed, crew, t, true man, decision (who / None / unsure),
the truth of the ledger man chosen, and for every candidate ledger man its features and whether he is the same man."""
import json, glob, sys, os
out, dirs = sys.argv[1], sys.argv[2:]
seen = {}
for d in dirs:
    for f in glob.glob(os.path.join(d, "*.json")):
        j = json.load(open(f))
        if j.get("night") or j["threats"] == 0 or not j.get("reads"):
            continue
        seen.setdefault(j["seed"], j)
rows = []
for s, j in seen.items():
    reps = [r for r in j["reads"] if r.get("report")]
    trs = j["truth_reports"]
    if len(reps) != len(trs):
        continue
    man_true = []
    for r in j["reads"]:
        if "who" not in r and not r.get("report"):
            continue
        tm = r.get("true")
        if "cands" in r and isinstance(tm, int) :
            cands = []
            for c in r["cands"]:
                k = c[0]
                if k >= len(man_true):
                    continue
                cands.append(dict(k=k, d_all=c[1], dist=c[2], dt=c[3], rdist=c[4], rdt=c[5], runner=c[6], apart=c[7], gap=c[9],
                                  ang=c[10] if len(c) > 10 else None, d=c[11] if len(c) > 11 else None, p=c[12] if len(c) > 12 else None,
                                  same=man_true[k][0] == tm, kv=man_true[k][1]))
            rows.append(dict(seed=str(s), crew=j["threats"], t=r.get("t"), true=tm, inside=r.get("inside"), who=r.get("who"), why=r.get("why"),
                             p_same=r.get("p_same"), p=r.get("p"), report=bool(r.get("report")), unsure=bool(r.get("unsure")),
                             deferred=bool(r.get("deferred")), partial=bool(r.get("partial")), runner=r.get("runner"), track=r.get("track"),
                             trk=r.get("trk"), xy=r.get("xy"), txy=r.get("true_xy"), cands=cands, nmen=len(man_true), zi=r.get("zi")))
        if r.get("report"):
            v = trs[len(man_true)]
            man_true.append((r.get("true"), v["verdict"]))
json.dump(rows, open(out, "w"))
print("flights", len(seen), "decisions", len(rows))
