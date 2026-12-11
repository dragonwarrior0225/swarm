"""Day mistakes by cause, re-weighted per 2000 seeds: python3 dbg/an1209d/day_funnel.py DIR [DIR...] [--crew]
Needs flights logged with truth-labelled close-ups (`reads` with `true`). The first dir holding a seed wins."""
import json, glob, sys, collections, os
dirs = [a for a in sys.argv[1:] if not a.startswith("--")]
by_crew = "--crew" in sys.argv
seen = {}
for d in dirs:
    for f in glob.glob(os.path.join(d, "*.json")):
        j = json.load(open(f))
        if j.get("night") or j["threats"] == 0:
            continue
        if not any("true" in r for r in j.get("reads") or []) and j.get("reads"):
            continue
        seen.setdefault(j["seed"], j)
mix = {1: .45, 2: .35, 3: .13, 4: .05, 5: .02}
ncrew = collections.Counter(j["threats"] for j in seen.values())
W = {c: mix[c] * 400 / ncrew[c] for c in ncrew}
cause = collections.Counter(); causew = collections.Counter(); cc = collections.Counter()
for s, j in seen.items():
    c = j["threats"]; w = W[c]
    rep = set()
    j["reads"] = j.get("reads") or []
    reps = [r for r in j["reads"] if r.get("report")]
    for i, tr in enumerate(j["truth_reports"]):
        if tr["verdict"] == "valid":
            rep.add(tr["who"]["thief"])
        else:
            k = "FA " + tr["verdict"]
            cause[k] += 1; causew[k] += w; cc[(k, c)] += w
    for m in range(c):
        if m in rep:
            continue
        rs = [r for r in j["reads"] if r.get("true") == m]
        st = j["stages"].get(str(m), {})
        inside_s = sum(v for k, v in st.items() if not k.startswith("out:"))
        if not rs:
            k = "never close-up'd" + (", inside <= 20 s" if inside_s <= 20 else "")
        else:
            conf = [r for r in rs if r.get("p", 0) >= 0.6 and r.get("inside")]
            confany = [r for r in rs if r.get("p", 0) >= 0.6]
            if not confany: k = "close-up never sure (p < 0.6)"
            elif not conf: k = "sure only while outside the fence"
            else:
                rp = [r for r in conf if r.get("report")]
                if rp: k = "reported, judged bad (his own report failed)"
                elif any(isinstance(r.get("who"), int) for r in conf): k = "held as a reported man"
                elif any(r.get("who") == "unsure" for r in conf): k = "unsure, never settled"
                elif any(r.get("qwait") for r in conf): k = "box gate wait, never settled"
                elif any(r.get("deferred") for r in conf): k = "put off (fence / far) and not taken up"
                elif any(r.get("partial") for r in conf): k = "half hidden veto"
                else: k = "other"
        k = "MISS " + k
        cause[k] += 1; causew[k] += w; cc[(k, c)] += w
print("day theft seeds", len(seen), dict(sorted(ncrew.items())))
tot = sum(causew.values())
print(f"total per 2000: {tot:.1f}  (missed {sum(v for k, v in causew.items() if k.startswith('MISS')):.1f}, FA {sum(v for k, v in causew.items() if k.startswith('FA')):.1f})")
print("per 2000 by crew:", {c: round(sum(v for (k, c2), v in cc.items() if c2 == c), 1) for c in sorted(ncrew)})
for k, v in sorted(causew.items(), key=lambda x: -x[1]):
    line = f"  {cause[k]:3d} {v:5.1f}  {k}"
    if by_crew:
        line += "   " + " ".join(f"{c}:{cc[(k, c)]:.1f}" for c in sorted(ncrew))
    print(line)
