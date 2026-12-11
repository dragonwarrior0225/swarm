import json, glob, sys, collections
dirs = sys.argv[1].split(","); crew = int(sys.argv[2])
for when in ("day","night"):
    miss, fa, n, men = collections.Counter(), collections.Counter(), 0, 0
    for d in dirs:
        for f in glob.glob(f"/root/swarm_dev/c40/{d}/*.json"):
            r = json.load(open(f))
            if r["threats"] != crew or r["night"] != (when=="night"): continue
            n += 1; men += r["threats"]
            got = {q["who"]["thief"] for q in r["truth_reports"] if q["verdict"] == "valid" and q["who"]}
            for v in r["verdicts"]:
                if v != "valid": fa[v] += 1
            for k, st in r["stages"].items():
                k = int(k)
                inside_s = sum(c for s, c in st.items() if not s.startswith("out:"))
                if k in got or inside_s == 0: continue
                reads = [x for x in r["reads"] if x.get("true") == k]
                ran = any("run" in s for s in st); hid = any("hide" in s for s in st)
                if not reads: cause = "never zoomed" + (" (ran)" if ran else " (hid)" if hid else "")
                elif any(isinstance(x.get("who"), int) for x in reads if x.get("inside") is not False): cause = "held"
                elif any(x.get("unsure") for x in reads): cause = "unsure"
                elif any(x.get("partial") for x in reads): cause = "partial"
                elif any(x.get("deferred") for x in reads) or all(x.get("inside") is False for x in reads): cause = "fence" + (" (ran)" if ran else "")
                else: cause = "not confirmed" + (" (ran)" if ran else " (hid)" if hid else "")
                miss[cause] += 1
    print(f"crew {crew} {when}: {n} seeds, missed {sum(miss.values())}, FA {sum(fa.values())}, per seed {(sum(miss.values())+sum(fa.values()))/max(n,1):.3f}")
    print("  missed:", ", ".join(f"{k} {v}" for k, v in miss.most_common()))
    print("  FA:", ", ".join(f"{k} {v}" for k, v in fa.most_common()))
