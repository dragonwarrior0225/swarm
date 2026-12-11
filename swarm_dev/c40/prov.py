"""Identity holds by view provenance (pv97 logs): right vs wrong, whether the closest stored view was polluted (taken
of another man), and what rules on 'trusted' views (report + reporter-track gathers) would change.
  python c40/prov.py DIR"""
import json, glob, sys, collections
import numpy as np
CLOSE, REOPEN_D, VETO = 0.25, 0.4, 0.5
rows = []
for f in sorted(glob.glob(f"/root/swarm_dev/c40/{sys.argv[1]}/*.json")):
    r = json.load(open(f))
    got = {q["who"]["thief"] for q in r["truth_reports"] if q["verdict"] == "valid" and q["who"]}
    reads = r["reads"]
    byzi = {x.get("zi"): x for x in reads if x.get("zi") is not None}
    ledger = []
    for x in reads:
        if x.get("report"):
            ledger.append(x.get("true")); continue
        w = x.get("who")
        if x.get("why") not in ("look", "close look", "reopen look") or not isinstance(w, int) or w >= len(ledger):
            continue
        if not isinstance(x.get("true"), int) or not isinstance(ledger[w], int):
            continue
        k, m = x["true"], ledger[w]
        vs = (x.get("vs") or {}).get(str(w))
        c = [q for q in x.get("cands") or [] if q[0] == w]
        if not vs or not c:
            continue
        src, zi, d_rep, d_tr, nv = vs
        vt = byzi.get(zi, {}).get("true")
        polluted = vt != m
        rows.append(dict(seed=r["seed"], night=r["night"], why=x["why"], right=(k == m), unrep=(k not in got), k=k, m=m,
                         d_all=c[0][1], d_rep=d_rep, d_tr=d_tr, src=src, polluted=polluted, apart=c[0][7], nv=nv, t=x["t"]))
C = collections.Counter()
for q in rows:
    C[("N" if q["night"] else "D", q["why"], "right" if q["right"] else ("WRONG-unrep" if q["unrep"] else "wrong-rep"),
       "polluted" if q["polluted"] else "clean", q["src"])] += 1
for k in sorted(C): print(k, C[k])
print()
for night in (False, True):
    for why in ("close look", "reopen look", "look"):
        s = [q for q in rows if q["night"] == night and q["why"] == why]
        if not s: continue
        for lab, f in (("right", lambda q: q["right"]), ("WRONG-unrep", lambda q: not q["right"] and q["unrep"])):
            a = [q for q in s if f(q)]
            if not a: continue
            dt = [q["d_tr"] for q in a if q["d_tr"] is not None]
            print("N" if night else "D", why, lab, len(a), "d_all med %.2f" % np.median([q["d_all"] for q in a]),
                  "d_trusted med %.2f" % (np.median(dt) if dt else -1), "d_rep med %.2f" % np.median([q["d_rep"] for q in a]),
                  "apart", sum(q["apart"] for q in a))
# rule: close look / reopen keep / veto keep judged on trusted views
for night in (False, True):
    for why, cut in (("close look", CLOSE), ("reopen look", REOPEN_D)):
        s = [q for q in rows if q["night"] == night and q["why"] == why]
        flip = [q for q in s if q["d_tr"] is None or q["d_tr"] >= cut]
        print("N" if night else "D", why, "trusted-view rule flips: right", sum(q["right"] for q in flip),
              "wrong-unrep", sum((not q["right"]) and q["unrep"] for q in flip), "wrong-rep", sum((not q["right"]) and not q["unrep"] for q in flip),
              "| unique missed men touched", len({(q["seed"], q["k"]) for q in flip if not q["right"] and q["unrep"]}))
