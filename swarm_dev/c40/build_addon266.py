"""Jobs for the pre-registered add-on test c40/confirm_addon266.json (v266 vs v260): python3 c40/build_addon266.py STAGE
STAGE 1: needs every v260 flight of stage 1 and the empties on disk. Trigger = the v260 flight has a read with a truthy
'deferred'. Writes c40/ca{STAGE}_trig.txt, c40/cae_trig.txt, c40/ca_ctl.txt and c40/jobs_ca{STAGE}.txt; prints counts only."""
import json, os, sys, random
st = sys.argv[1]
P = json.load(open("c40/confirm_addon266.json")); D = P["dirs"]
seeds = [str(s) for c in P["stage" + st].values() for s in c]
base = D["base_stage" + st]
miss = [s for s in seeds if not os.path.exists(f"{base}/{s}.json")] + [s for s in P["empties"] if not os.path.exists(f"{D['base_empties']}/{s}.json")]
if miss:
    print(f"{len(miss)} base flights not on disk yet"); sys.exit(1)
def trig(path):
    j = json.load(open(path))
    return any(r.get("deferred") for r in j.get("reads") or [])
t1 = [s for s in seeds if trig(f"{base}/{s}.json")]
te = [str(s) for s in P["empties"] if trig(f"{D['base_empties']}/{s}.json")]
open(f"c40/ca{st}_trig.txt", "w").write("".join(s + "\n" for s in t1))
jobs = [f"v266 {D['stage' + st]} {s}" for s in t1]
if st == "1":
    open("c40/cae_trig.txt", "w").write("".join(s + "\n" for s in te))
    rest = sorted(set(seeds) - set(t1)); random.Random(0x266).shuffle(rest); ctl = rest[:10]
    open("c40/ca_ctl.txt", "w").write("".join(s + "\n" for s in ctl))
    jobs += [f"v266 {D['empties']} {s}" for s in te] + [f"v266 {D['night']} {s}" for s in P["night_same"]] + [f"v266 {D['controls']} {s}" for s in ctl]
random.Random(0x2661).shuffle(jobs)
open(f"c40/jobs_ca{st}.txt", "w").write("".join(j + "\n" for j in jobs))
print(f"stage {st}: {len(t1)} trigger seeds of {len(seeds)}" + (f"; empties trigger {len(te)} of {len(P['empties'])}; night 20; controls 10" if st == "1" else "") + f"; jobs {len(jobs)}")
