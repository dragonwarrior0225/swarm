"""Screen read-out of a v260 variant that differs only on trigger flights:
python3 c40/read_s26x.py CAND_DIR TRIGGER_LIST UNIVERSE_LIST
Universe = dev seeds flown by v260 (c40/dd1_v260); the variant was flown on the trigger seeds only, elsewhere its
flight is v260's own. Refuses unless every trigger flight is on disk. Per 2000 seeds, crew-weighted, all-seed units."""
import json, os, sys, subprocess
cd, tl, ul = sys.argv[1:4]
trig = [l.strip() for l in open(tl) if l.strip()]; uni = [l.strip() for l in open(ul) if l.strip()]
miss = [s for s in trig if not (os.path.exists(f"{cd}/{s}.json") and os.path.getsize(f"{cd}/{s}.json") > 0)]
if miss:
    print(f"{len(miss)} of {len(trig)} trigger flights not done yet: no read-out"); sys.exit(1)
tag = os.path.basename(cd.rstrip("/"))
tc, tb = f"c40/tmp_{tag}_cand", f"c40/tmp_{tag}_base"
ts = set(trig)
for t, cand in ((tc, True), (tb, False)):
    os.makedirs(t, exist_ok=True)
    for f in os.listdir(t):
        os.unlink(os.path.join(t, f))
    for s in uni:
        src = f"{cd}/{s}.json" if (cand and s in ts) else f"c40/dd1_v260/{s}.json"
        os.symlink(os.path.realpath(src), f"{t}/{s}.json")
plan = f"c40/tmp_{tag}_plan.json"
json.dump({"seeds": uni, "weights_crew": {"1": .45, "2": .35, "3": .13, "4": .05, "5": .02}}, open(plan, "w"))
for cmd in (["python3", "dbg/an1209d/cmp_day.py", plan, tc, tb],
            ["python3", "dbg/an1209d/day_funnel.py", tb, "--crew"],
            ["python3", "dbg/an1209d/day_funnel.py", tc, "--crew"]):
    print("\n$", " ".join(cmd)); sys.stdout.flush()
    out = subprocess.run(cmd, capture_output=True, text=True)
    print("\n".join((out.stdout + out.stderr).splitlines()[:40]))
L = lambda f: json.load(open(f))
ca = [L(f"{cd}/{s}.json") for s in trig]; ba = [L(f"c40/dd1_v260/{s}.json") for s in trig]
print(f"\ntrigger flights {len(trig)} of {len(uni)}: base missed {sum(j['missed'] for j in ba)} FA {sum(j['fa'] for j in ba)} | cand missed {sum(j['missed'] for j in ca)} FA {sum(j['fa'] for j in ca)}")
print("cand not landed", sum(1 for j in ca if not j.get("landed")), "| landing time mean", round(sum(j["timeline"][-1][0] for j in ca) / len(ca), 1), "vs", round(sum(j["timeline"][-1][0] for j in ba) / len(ba), 1), "| latest", max(j["timeline"][-1][0] for j in ca),
      "| coverage", round(sum(j["coverage"] for j in ca) / len(ca), 4), "vs", round(sum(j["coverage"] for j in ba) / len(ba), 4),
      "| score", round(sum(j["score"] for j in ca) / len(ca), 4), "vs", round(sum(j["score"] for j in ba) / len(ba), 4))
print("Tracebacks", open(f"{cd}/log.txt", errors="replace").read().count("Traceback") if os.path.exists(f"{cd}/log.txt") else "no log")
