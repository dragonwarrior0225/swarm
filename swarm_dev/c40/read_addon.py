"""Read-out of the pre-registered add-on test c40/confirm_addon266.json: python3 c40/read_addon.py 1 | 12
v266 flown on trigger seeds only; elsewhere its flight is the v260 flight. Refuses unless every flight is on disk."""
import json, os, sys, subprocess
st = sys.argv[1]
P = json.load(open("c40/confirm_addon266.json")); D = P["dirs"]
L = lambda f: json.load(open(f))
ok = lambda f: os.path.exists(f) and os.path.getsize(f) > 0
seeds, need, src_c = [], [], {}
for k in st:
    ss = [str(s) for c in P["stage" + k].values() for s in c]
    if not os.path.exists(f"c40/ca{k}_trig.txt"):
        print(f"stage {k}: trigger list not built yet: no read-out"); sys.exit(1)
    tr = set(l.strip() for l in open(f"c40/ca{k}_trig.txt") if l.strip())
    for s in ss:
        b = f"{D['base_stage' + k]}/{s}.json"; c = f"{D['stage' + k]}/{s}.json" if s in tr else b
        need += [b, c]; src_c[s] = (b, c)
    seeds += ss
te = set(l.strip() for l in open("c40/cae_trig.txt") if l.strip())
emp = {str(s): (f"{D['empties']}/{s}.json" if str(s) in te else f"{D['base_empties']}/{s}.json") for s in P["empties"]}
ctl = [l.strip() for l in open("c40/ca_ctl.txt") if l.strip()]
need += list(emp.values()) + [f"{D['night']}/{s}.json" for s in P["night_same"]] + [f"{D['base_night']}/{s}.json" for s in P["night_same"]]
need += [f"{D['controls']}/{s}.json" for s in ctl]
miss = [f for f in need if not ok(f)]
if miss:
    print(f"stage {st}: {len(miss)} of {len(need)} flights not done yet: no read-out"); sys.exit(1)
tb, tc = f"c40/tmp_ca{st}_base", f"c40/tmp_ca{st}_cand"
for t, i in ((tb, 0), (tc, 1)):
    os.makedirs(t, exist_ok=True)
    for f in os.listdir(t):
        os.unlink(os.path.join(t, f))
    for s in seeds:
        os.symlink(os.path.abspath(src_c[s][i]), f"{t}/{s}.json")
plan = f"c40/tmp_ca{st}_plan.json"
json.dump({"seeds": seeds, "weights_crew": P["weights_crew"]}, open(plan, "w"))
for cmd in (["python3", "dbg/an1209d/cmp_day.py", plan, tc, tb],
            ["python3", "dbg/an1209d/day_funnel.py", tb, "--crew"],
            ["python3", "dbg/an1209d/day_funnel.py", tc, "--crew"]):
    print("\n$", " ".join(cmd)); sys.stdout.flush()
    out = subprocess.run(cmd, capture_output=True, text=True)
    print("\n".join((out.stdout + out.stderr).splitlines()[:40]))
land = lambda j: j.get("landed", j.get("end") == "landed")
key = lambda j: ([(round(r["t"], 2), r["verdict"]) for r in j.get("truth_reports", [])], j["missed"], j["fa"])
trf = [s for s in seeds if src_c[s][0] != src_c[s][1]]
ca = [L(src_c[s][1]) for s in trf]; ba = [L(src_c[s][0]) for s in trf]
print("\n== side conditions")
print(f"trigger flights {len(trf)} of {len(seeds)}: base missed {sum(j['missed'] for j in ba)} FA {sum(j['fa'] for j in ba)} | cand missed {sum(j['missed'] for j in ca)} FA {sum(j['fa'] for j in ca)}")
print("cand not landed", sum(1 for j in ca if not land(j)), "| coverage", round(sum(j["coverage"] for j in ca) / len(ca), 4), "vs", round(sum(j["coverage"] for j in ba) / len(ba), 4),
      "| act errors", sum(j.get("act_errors", 0) for j in ca))
p99 = sorted(j["act_ms_p99"] for j in ca)
print(f"cand act p99 per flight: median {p99[len(p99) // 2]:.0f} ms, worst {p99[-1]:.0f} ms (machine loaded)")
em = [L(f) for f in emp.values()]
print(f"empties {len(em)} ({len(te)} flown by v266): false alarms {sum(j['fa'] for j in em)} | not landed {sum(1 for j in em if not land(j))}")
nsame = sum(1 for s in P["night_same"] if key(L(f"{D['night']}/{s}.json")) == key(L(f"{D['base_night']}/{s}.json")))
csame = sum(1 for s in ctl if key(L(f"{D['controls']}/{s}.json")) == key(L(f"{D['base_stage1']}/{s}.json")))
print(f"night seeds identical to v260: {nsame} of {len(P['night_same'])} | controls identical to v260: {csame} of {len(ctl)}")
for d in sorted(set([D["stage" + k] for k in st] + [D["empties"], D["night"], D["controls"]])):
    lg = open(f"{d}/log.txt", errors="replace").read() if os.path.exists(f"{d}/log.txt") else ""
    print(d, "Tracebacks in log:", lg.count("Traceback"))
