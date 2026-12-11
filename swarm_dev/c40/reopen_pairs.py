"""Reopen events (two tracks both put down as man m, seen apart): which track is truly m, and whether the
next looks' distance to m's report view (d_rep) / trusted views (d_tr) / all views (d_all) pick him."""
import json, glob, sys, collections, math
C = collections.Counter(); ex = []
for f in sorted(glob.glob(f"/root/swarm_dev/c40/{sys.argv[1]}/*.json")):
    r = json.load(open(f))
    got = {q["who"]["thief"] for q in r["truth_reports"] if q["verdict"] == "valid" and q["who"]}
    ledger = []
    for x in r["reads"]:
        if x.get("report"): ledger.append(x.get("true"))
    seen = set()
    for ev in r.get("reopen_log", []):
        t, ia, ib, m, ra, rb, xa, xb, truth = ev
        key = (min(ia, ib), max(ia, ib), m)
        if key in seen: continue
        seen.add(key)
        if m >= len(ledger) or not isinstance(ledger[m], int): continue
        def who(xy):
            best = min(((math.dist(xy, q[1:3]), q[0]) for q in truth), default=(99, None))
            return best[1] if best[0] < 3.0 else None
        wa, wb = who(xa), who(xb)
        M = ledger[m]
        state = ("A is m" if wa == M else "B is m" if wb == M else "neither is m")
        # next identity look on each track
        nxt = {}
        for tid in (ia, ib):
            for x in r["reads"]:
                if x.get("track") == tid and x["t"] >= t - 0.3 and x.get("vs") is not None and str(m) in x["vs"]:
                    nxt[tid] = (x["vs"][str(m)], x.get("why"), x.get("who"), x.get("true")); break
        rep_ok = None
        if ia in nxt and ib in nxt and state != "neither is m":
            da, db = nxt[ia][0][2], nxt[ib][0][2]
            pick_a = da < db
            rep_ok = (pick_a and wa == M) or ((not pick_a) and wb == M)
            ta, tb = nxt[ia][0][3], nxt[ib][0][3]
            tr_ok = None if ta is None or tb is None else ((ta < tb) and wa == M) or ((ta >= tb) and wb == M)
            C[("both looked", "d_rep picks right" if rep_ok else "d_rep picks WRONG")] += 1
            C[("both looked", "d_tr picks right" if tr_ok else "d_tr picks WRONG" if tr_ok is False else "d_tr n/a")] += 1
        other = wb if wa == M else wa
        C[(state, "reporter in pair" if (ra or rb) else "no reporter", "other unreported" if (other is not None and other not in got and other != M) else "other reported/none")] += 1
        if len(ex) < 25: ex.append((r["seed"] % 100000, t, ia, ib, m, M, wa, wb, ra, rb, {k: v[0][2:4] + [v[1], v[2], v[3]] for k, v in nxt.items()}))
for k in sorted(C, key=str): print(k, C[k])
for e in ex: print(e)
