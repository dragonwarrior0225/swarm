"""After the follow-up dev arms: pick the confirmation candidate by the pre-registered rule of c40/dev_crew1208.json
(best of base, base+side, base+fit by the re-weighted paired diff vs v228 on the 204 dev seeds; only if below 0), name it
in c40/confirm1208.json with its sha256, write the stage-1 jobs and launch them.   python3 dbg/an1208/auto_confirm.py [DRY]"""
import json, os, sys, hashlib, subprocess, datetime
import numpy as np
os.chdir("/root/swarm_dev")
CREW = {1: 0.45, 2: 0.35, 3: 0.13, 4: 0.05, 5: 0.02}
dry = len(sys.argv) > 1
dec = json.load(open("c40/dfollow_decision.json"))
plan = json.load(open("c40/dev_crew1208.json"))
seeds = [(int(k), s) for k, v in plan["seeds"].items() for s in v]


def load(f):
    try:
        r = json.load(open(f))
    except Exception:  # noqa: BLE001
        return None
    return r if "truth_reports" in r else None


def mist(r):
    valid = {q["who"]["thief"] for q in r["truth_reports"] if q["verdict"] == "valid" and q.get("who")}
    return int(r["threats"]) - len(valid) + sum(1 for q in r["truth_reports"] if q["verdict"] != "valid")


B = {s: load(f"c40/dcrew_v228/{s}.json") for _k, s in seeds}
arms = [(dec["base"], f"c40/dcrew_{dec['base']}")] + [tuple(f) for f in dec["follow"]]
stat = {}
for a, d in arms:
    C = {s: load(f"{d}/{s}.json") for _k, s in seeds}
    m = v = 0.0
    n = 0
    for k in CREW:
        dd = np.array([mist(C[s]) - mist(B[s]) for kk, s in seeds if kk == k and B[s] is not None and C[s] is not None], float)
        n += len(dd)
        if len(dd):
            m += CREW[k] * dd.mean(); v += (CREW[k] * (dd.std(ddof=1) / np.sqrt(len(dd)) if len(dd) > 1 else 0.0)) ** 2
    stat[a] = (400 * m, 400 * v ** 0.5, n)
now = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
best = min(stat, key=lambda a: stat[a][0])
msg = f"{now} workspace-86: follow-up dev arms complete; re-weighted diff vs v228 per 2000 on the dev seeds: " + \
      ", ".join(f"{a} {stat[a][0]:+.1f} +- {stat[a][1]:.1f} (n {stat[a][2]})" for a in stat) + f"; best {best}"
print(msg)
conf = json.load(open("c40/confirm1208.json"))
if stat[best][0] >= 0:
    print("no arm below v228: no confirmation launched")
    if not dry:
        open("c40/k223_actions.log", "a").write(msg + "; no arm below v228, no confirmation launched\n")
    sys.exit(0)
if dry:
    print("DRY: would name", best)
    sys.exit(0)
assert str(conf["candidate"]).startswith("TO BE NAMED") and "candidate_dir" not in conf, "candidate already named"
assert not os.path.exists("c40/conf_cand_t") and not os.path.exists("c40/conf_base_t"), "confirmation dirs exist"
sha = hashlib.sha256(open(f"{best}/drone_agent.py", "rb").read()).hexdigest()
conf["candidate"] = f"{best} (named {now} by dbg/an1208/auto_confirm.py from the follow-up dev arms: {msg})"
conf["candidate_dir"] = best
conf["candidate_sha256"] = sha
json.dump(conf, open("c40/confirm1208.json", "w"), indent=1)
subprocess.run(["python3", "dbg/an1208/mk_conf_jobs.py", "1"], check=True)
subprocess.Popen("setsid nohup sh c40/run_c202m.sh c40/jobs_conf1208_s1.txt 88 > c40/jobs_conf1208_s1.log 2>&1 &", shell=True)
open("c40/k223_actions.log", "a").write(msg + f"; candidate {best} sha {sha[:12]} named in c40/confirm1208.json; stage 1 launched "
                                       "(c40/jobs_conf1208_s1.txt, marker .done, read python3 dbg/an1208/cmp_conf1208.py 1)\n")
print("named", best, sha[:12], "and launched stage 1")
