"""Who is still missed under the v221 rules (replay), by what the man did: heard the drone or not, his reaction, when he came in.
   python3 dbg/an1207/miss_story.py [REPLAY_JSON]"""
import json, sys, collections
import numpy as np
J = json.load(open(sys.argv[1] if len(sys.argv) > 1 else "/root/swarm_dev/dbg/an1207/rp_v221.json"))
C = collections.Counter(); ex = collections.defaultdict(list)
rows = []
for j in J:
    n = j["threats"]
    if n == 0:
        continue
    r = json.load(open(f"/root/swarm_dev/c40/{j['d']}/{j['seed']}.json"))
    got = set(j["valid"])
    hear, stages = r.get("hear", {}), r.get("stages", {})
    # time each man stepped in: first step count of stages not starting with "out:" - approximated by the number of steps outside
    for k in range(n):
        h = hear.get(str(k), {}) or {}
        st = stages.get(str(k), {}) or {}
        fh = h.get("first_hear")
        reacts = [x[1] for x in h.get("reactions", [])]
        out_steps = sum(v for s, v in st.items() if s.startswith("out:"))
        in_steps = sum(v for s, v in st.items() if not s.startswith("out:"))
        ran = any(s in ("reaction:run", "leaving", "running") or "run" in s for s in st)
        hid = any("hide" in s for s in st)
        rows.append(dict(fl=j["seed"], d=j["d"], cls=j["cls"], n=n, k=k, got=k in got, heard=fh is not None, hear_t=(fh or {}).get("t"), hear_dist=(fh or {}).get("dist"),
                         react=(fh or {}).get("reaction"), bolts=(fh or {}).get("bolts"), seen_before=(fh or {}).get("seen_before"), stage_h=(fh or {}).get("stage"),
                         out_s=out_steps, in_s=in_steps, ran=ran, hid=hid, stages=st, seen_at=h.get("seen_at")))
print("men", len(rows), "missed", sum(not r["got"] for r in rows), "| stage names:", sorted({s for r in rows for s in r["stages"]}))
def tab(name, key):
    c = collections.Counter(); m = collections.Counter()
    for r in rows:
        k = key(r); c[k] += 1; m[k] += (not r["got"])
    print(name)
    for k in sorted(c, key=lambda k: str(k)):
        print(f"   {str(k):34s} men {c[k]:5d} missed {m[k]:4d} ({100.0 * m[k] / c[k]:5.1f} %)")
tab("heard the drone at some time", lambda r: r["heard"])
tab("reaction at first hearing", lambda r: r["react"])
tab("ran (any run stage)", lambda r: r["ran"])
tab("hid (any hide stage)", lambda r: r["hid"])
tab("heard before any picture showed him", lambda r: (r["heard"], r["seen_before"]))
tab("steps inside (x 0.5 s?)", lambda r: "0" if r["in_s"] == 0 else ("1-40" if r["in_s"] <= 40 else ("41-120" if r["in_s"] <= 120 else ("121-240" if r["in_s"] <= 240 else "241+"))))
tab("crew size, order", lambda r: (r["n"], r["k"]))
json.dump(rows, open("/root/swarm_dev/dbg/an1207/miss_story.json", "w"))
