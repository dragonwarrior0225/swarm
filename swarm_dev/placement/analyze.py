import json, statistics as st, sys
def _ok(l):
    try:
        return json.loads(l)["rows"]
    except Exception:
        return []
rows=[x for l in open(sys.argv[1]) for x in _ok(l)]
rows=[r for r in rows if not r["day"] or r["v"] >= 0.33]      # the agent ignores the top third by day
def q(xs, p): xs=sorted(xs); return xs[min(len(xs)-1, int(p*len(xs)))] if xs else float("nan")
print(len(rows), "detections on thieves the agent uses (score >= 0.35)")
for day in (True, False):
    R=[r for r in rows if r["day"]==day]
    print("day" if day else "night", len(R))
    for tag, name in (("c","box centre (agent today)"),("b","box bottom (feet)")):
        al=[r[tag+"_along"] for r in R]; ac=[r[tag+"_across"] for r in R]
        tot=[(a*a+c*c)**0.5 for a,c in zip(al,ac)]
        print(f"   {name:26} along median {st.median(al):+.2f}  |err| p50 {q(tot,.5):.2f} p80 {q(tot,.8):.2f} p90 {q(tot,.9):.2f} p95 {q(tot,.95):.2f}  |across| p90 {q([abs(x) for x in ac],.9):.2f}")
    for lo,hi in ((0,0.45),(0.45,0.6),(0.6,0.75),(0.75,1.01)):
        S=[r for r in R if lo<=r["v"]<hi]
        if S: print(f"      v {lo:.2f}-{hi:.2f} (frame height): n {len(S):4d}  centre |err| p50 {q([(r['c_along']**2+r['c_across']**2)**0.5 for r in S],.5):5.2f} p90 {q([(r['c_along']**2+r['c_across']**2)**0.5 for r in S],.9):5.2f}   bottom |err| p50 {q([(r['b_along']**2+r['b_across']**2)**0.5 for r in S],.5):5.2f} p90 {q([(r['b_along']**2+r['b_across']**2)**0.5 for r in S],.9):5.2f}  range p50 {q([r['rng'] for r in S],.5):.1f}")
