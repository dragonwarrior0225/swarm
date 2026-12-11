"""Offline replay of v76's same-man decisions with an outfit veto: when the chosen man's outfit mismatch is >= CUT,
the sighting is taken as a new man instead. Counts at the sighting level (repeats = a known man's sighting taken as new,
holds = a new man's sighting taken as known) and at the man level (men never taken as new on any sighting inside).
  python c40/veto_replay.py DIR [DIR...]"""
import json, glob, sys, collections
import numpy as np
recs = []
for d in sys.argv[1:]:
    for f in glob.glob(f"{d}/*.json"):
        r = json.load(open(f))
        men = []
        for x in r["reads"]:
            t = x.get("true")
            if isinstance(t, int) and x.get("inside") is not False and x.get("why") in ("look", "close look"):
                known = t in [m for m in men if isinstance(m, int)]
                c = [c for c in x.get("cands") or [] if c[0] == x.get("who")]
                M = c[0][14] if c and len(c[0]) >= 15 else None
                tru = (men[x["who"]] == t) if isinstance(x.get("who"), int) and x["who"] < len(men) else None
                recs.append((r["seed"], t, known, x.get("why"), M, tru, bool(r["night"])))
            if x.get("report"):
                men.append(t)
print(len(recs), "sightings decided as a known man (look / close look)")
for cut in (99, 16, 15, 14, 13, 12.5, 12, 11):
    fix = harm = 0
    for seed, t, known, why, M, tru, night in recs:
        if M is None or M < cut:
            continue
        if tru is False:
            fix += 1      # held as the wrong man: vetoed -> new (a report of a man not yet reported, or a repeat if known)
        elif tru is True:
            harm += 1     # rightly him: vetoed -> a repeat
    print(f"veto M >= {cut}: wrong-man decisions vetoed {fix}, right decisions vetoed (new repeats) {harm}")
