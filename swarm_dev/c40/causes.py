"""Why each man was missed and what each false alarm was, per run: python c40/causes.py DIR [day|night] [SEEDFILE]"""
import json, glob, sys, collections
d = sys.argv[1]; when = sys.argv[2] if len(sys.argv) > 2 else "all"
only = set(open(sys.argv[3]).read().split()) if len(sys.argv) > 3 else None
miss, fa, n, men, valid = collections.Counter(), collections.Counter(), 0, 0, 0
for f in glob.glob(f"/root/swarm_dev/c40/{d}/*.json"):
    r = json.load(open(f))
    if when != "all" and r["night"] != (when == "night"): continue
    if only is not None and str(r["seed"]) not in only: continue
    n += 1; men += r["threats"]; valid += r["valid"]
    got = {q["who"]["thief"] for q in r["truth_reports"] if q["verdict"] == "valid" and q["who"]}
    for v in r["verdicts"]:
        if v != "valid": fa[v] += 1
    for k, st in r["stages"].items():
        k = int(k)
        inside_s = sum(c for s, c in st.items() if not s.startswith("out:"))
        if k in got or inside_s == 0: continue
        reads = [x for x in r["reads"] if x.get("true") == k]
        ran = any("run" in s for s in st); hid = any("hide" in s for s in st)
        if not reads:
            cause = "never zoomed" + (" (ran)" if ran else " (hid)" if hid else "")
        elif any(isinstance(x.get("who"), int) for x in reads if x.get("inside") is not False):
            cause = "held as another man"
        elif any(x.get("unsure") for x in reads):
            cause = "left unsure"
        elif any(x.get("partial") for x in reads):
            cause = "partial box"
        elif any(x.get("deferred") for x in reads) or all(x.get("inside") is False for x in reads):
            cause = "seen only at/outside the fence" + (" (ran)" if ran else "")
        else:
            cause = "zoomed, not confirmed" + (" (ran)" if ran else " (hid)" if hid else "")
        miss[cause] += 1
print(f"{d} {when}: {n} seeds, {men} men, valid {valid}, missed {sum(miss.values())}, false alarms {sum(fa.values())}")
print("  missed:", ", ".join(f"{k} {v}" for k, v in miss.most_common()))
print("  false alarms:", ", ".join(f"{k} {v}" for k, v in fa.most_common()))
