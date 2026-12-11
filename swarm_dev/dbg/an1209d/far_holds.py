"""Offline look at far 'same man' calls (flights logged with truth-labelled close-ups AND the 1 s timeline):
  python3 dbg/an1209d/far_holds.py DIR [DIR...]
For each close-up put down as an already reported man M standing >= DMIN m from M's last place:
  - where M's true thief really is at that moment (still near his last place = an alibi a look-back could see),
  - whether another thief stands at M's last place (a false alibi when the call was right),
  - what M's true thief was doing when last seen (walking or working)."""
import json, glob, os, sys, collections
import numpy as np
dirs = sys.argv[1:]
WALK = ("getting in", "arrival", "moving on", "lookout", "reaction: run", "carry", "leaving")
seen = {}
for d in dirs:
    for f in glob.glob(os.path.join(d, "*.json")):
        j = json.load(open(f))
        if j.get("night") or j["threats"] < 2 or not j.get("reads") or not j.get("timeline"):
            continue
        if not any("true" in r for r in j["reads"]):
            continue
        seen.setdefault(str(j["seed"]), j)
print("crew flights with truth + timeline:", len(seen))


def pos(j, m, t):
    tl = j["timeline"]
    i = int(np.argmin([abs(row[0] - t) for row in tl]))
    row = tl[i]
    return row[2 + m] if 2 + m < len(row) else None


rows = []
for s, j in seen.items():
    reps = [r for r in j["reads"] if r.get("report")]
    if len(reps) != len(j["truth_reports"]):
        continue
    men = []
    for r in j["reads"]:
        tm = r.get("true")
        w = r.get("who")
        if isinstance(w, int) and isinstance(tm, int) and w < len(men) and r.get("cands"):
            c = next((x for x in r["cands"] if x[0] == w), None)
            mt = men[w]
            if c is not None and isinstance(mt[0], int) and mt[1] == "valid":
                last, t = c[8], r["t"]
                pm = pos(j, mt[0], t)                                   # M's true thief now
                pl = pos(j, mt[0], t - c[3])                            # ... and when last seen
                here = pm is not None and bool(pm[3])
                m_from_last = float(np.hypot(pm[0] - last[0], pm[1] - last[1])) if pm is not None else None
                other = []
                for m in range(j["threats"]):
                    if m in (tm, mt[0]):
                        continue
                    p = pos(j, m, t)
                    if p is not None and p[3]:
                        other.append(float(np.hypot(p[0] - last[0], p[1] - last[1])))
                rows.append(dict(seed=s, same=mt[0] == tm, dist=c[2], dt=c[3], d=c[1], p=r.get("p_same"), why=r.get("why"),
                                 m_from_last=m_from_last, m_here=here, other_min=min(other) if other else None,
                                 stage_last=None if pl is None else pl[2], stage_now=None if pm is None else pm[2],
                                 x_from_last=float(np.hypot(r["xy"][0] - last[0], r["xy"][1] - last[1])), t=t))
        if r.get("report"):
            v = j["truth_reports"][len(men)]
            men.append((r.get("true"), v["verdict"]))
json.dump(rows, open("dbg/an1209d/far_holds.json", "w"))
for DMIN in (12, 25):
    far = [x for x in rows if x["dist"] >= DMIN]
    print(f"\nsame-man calls with dist >= {DMIN} m: right {sum(x['same'] for x in far)}  wrong {sum(not x['same'] for x in far)}")
    for RAD in (6, 10, 15):
        c = collections.Counter()
        for x in far:
            if x["same"]:
                c["right: another man at M's last place (false alibi)" if (x["other_min"] is not None and x["other_min"] <= RAD) else "right: nobody there"] += 1
            else:
                al = x["m_here"] and x["m_from_last"] is not None and x["m_from_last"] <= RAD
                al2 = x["other_min"] is not None and x["other_min"] <= RAD
                c["WRONG: M himself still at his last place (alibi)" if al else "WRONG: another mate there (alibi by luck)" if al2 else "WRONG: nobody there"] += 1
        print(f"  look-back radius {RAD:2d} m:", dict(sorted(c.items())))
    c = collections.Counter()
    for x in far:
        st = x["stage_last"] or "?"
        c[("right" if x["same"] else "WRONG", "walking when last seen" if any(st.startswith(w[:10]) for w in WALK) else "working/other when last seen: " + st)] += 1
    for k, v in sorted(c.items()): print("   ", v, k)
