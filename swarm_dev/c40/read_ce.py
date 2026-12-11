"""Read-out of the pre-registered day confirmation (c40/confirm_day1210.json), candidate vs base v246:
python3 c40/read_ce.py 1      -- stage 1;   python3 c40/read_ce.py 12   -- stages 1+2 pooled.
Refuses unless every flight of both arms (and the empties and night flights) is on disk."""
import json, os, sys, subprocess, glob
st = sys.argv[1]
P = json.load(open("c40/confirm_day1210.json")); cand = P["candidate"]
assert cand, "no candidate named"
seeds = []
dirs = {"1": ("c40/ce1_v246", f"c40/ce1_{cand}"), "2": ("c40/ce2_v246", f"c40/ce2_{cand}")}
need = []
for k in st:
    ss = [str(s) for c in P["stage" + k].values() for s in c]
    seeds += ss
    for d in dirs[k]:
        need += [f"{d}/{s}.json" for s in ss]
need += [f"c40/cee_{cand}/{s}.json" for s in P["empties"]]
need += [f"c40/cen_{a}/{s}.json" for a in ("v246", cand) for s in P["night_same"]]
miss = [f for f in need if not (os.path.exists(f) and os.path.getsize(f) > 0)]
if miss:
    print(f"stage {st}: {len(miss)} of {len(need)} flights not done yet: no read-out"); sys.exit(1)
tb, tc = f"c40/tmp_ce{st}_base", f"c40/tmp_ce{st}_cand"
for t, i in ((tb, 0), (tc, 1)):
    os.makedirs(t, exist_ok=True)
    for f in os.listdir(t):
        os.unlink(os.path.join(t, f))
    for k in st:
        for s in [str(s) for c in P["stage" + k].values() for s in c]:
            os.symlink(os.path.abspath(f"{dirs[k][i]}/{s}.json"), f"{t}/{s}.json")
plan = f"c40/tmp_ce{st}_plan.json"
json.dump({"seeds": seeds, "weights_crew": P["weights_crew"]}, open(plan, "w"))
for cmd in (["python3", "dbg/an1209d/cmp_day.py", plan, tc, tb],
            ["python3", "dbg/an1209d/day_funnel.py", tb, "--crew"],
            ["python3", "dbg/an1209d/day_funnel.py", tc, "--crew"]):
    print("\n$", " ".join(cmd)); sys.stdout.flush()
    out = subprocess.run(cmd, capture_output=True, text=True)
    print("\n".join((out.stdout + out.stderr).splitlines()[:40]))
# side conditions
L = lambda f: json.load(open(f))
ca = [L(f"{tc}/{s}.json") for s in seeds]; ba = [L(f"{tb}/{s}.json") for s in seeds]
land = lambda j: j.get("landed", j.get("end") == "landed")
print("\n== side conditions")
print("theft flights not landed: cand", sum(1 for j in ca if not land(j)), "base", sum(1 for j in ba if not land(j)))
p99 = sorted(j["act_ms_p99"] for j in ca); mx = sorted(j["act_ms_max"] for j in ca)
print(f"cand act p99 per flight: median {p99[len(p99) // 2]:.0f} ms, worst {p99[-1]:.0f} ms | act max: median {mx[len(mx) // 2]:.0f}, worst {mx[-1]:.0f} (machine fully loaded)")
print(f"score mean: base {sum(j['score'] for j in ba) / len(ba):.4f} cand {sum(j['score'] for j in ca) / len(ca):.4f}")
em = [L(f"c40/cee_{cand}/{s}.json") for s in P["empties"]]
print(f"empties {len(em)}: false alarms {sum(j['fa'] for j in em)} in {sum(1 for j in em if j['fa'])} flights | not landed {sum(1 for j in em if not land(j))} | coverage {sum(j['coverage'] for j in em) / len(em):.4f} | night flights among them {sum(1 for j in em if j.get('night'))}")
same = 0; diff = []
for s in P["night_same"]:
    a, b = L(f"c40/cen_v246/{s}.json"), L(f"c40/cen_{cand}/{s}.json")
    ka = [(round(r["t"], 2), r["verdict"]) for r in a.get("truth_reports", [])]
    kb = [(round(r["t"], 2), r["verdict"]) for r in b.get("truth_reports", [])]
    if ka == kb and a["missed"] == b["missed"] and a["fa"] == b["fa"]:
        same += 1
    else:
        diff.append(s)
print(f"night seeds identical to v246: {same} of {len(P['night_same'])}", diff)
for d in sorted(set([dirs[k][1] for k in st] + [f"c40/cee_{cand}", f"c40/cen_{cand}"])):
    lg = open(f"{d}/log.txt", errors="replace").read() if os.path.exists(f"{d}/log.txt") else ""
    print(d, "Tracebacks in log:", lg.count("Traceback"))
