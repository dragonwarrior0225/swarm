"""Fly an agent up to T1 seconds and print what its dark-night mode did: the darkness judgement, the feed pattern, the
nose swing about the lane.  Dev only.   python weave_dbg.py AGENT_PY SEED T1"""
import sys, json, os, collections
sys.path.insert(0, "/root/swarm_dev"); sys.path.insert(0, "/root/swarm_dev/dbg")
import numpy as np
import harness
import collect123 as C
agent_path, seed, t1 = sys.argv[1], int(sys.argv[2]), float(sys.argv[3])
agent = harness.load_agent(agent_path)
G = type(agent).act.__globals__
FEED, HEADING, TILT, VELOCITY = G["FEED"], G["HEADING"], G["TILT"], G["VELOCITY"]
base = agent.act
rows = []
class Stop(Exception):
    pass
def act(observation):
    action = base(observation)
    env = C.G.get("env")
    if env is None:
        return action
    ep = env._solar
    st = np.asarray(observation["state"], dtype=float)
    rows.append((round(ep.time_s, 2), int(round(st[FEED])), round(float(st[HEADING]), 1), round(float(st[TILT]), 1),
                 round(float(np.hypot(*np.asarray(st[VELOCITY])[:2])), 2), bool(getattr(agent, "dark", False)), agent.frame_id))
    if ep.time_s > t1:
        raise Stop()
    return action
agent.act = act
try:
    harness.run(agent_path, seed, agent=agent)
except Stop:
    pass
R = rows
print("decisions", len(R), "night", agent.day is False, "dark", getattr(agent, "dark", None), "dark stats", [round(v, 3) for v in getattr(agent, "dark_stats", [])])
td = next((r[0] for r in R if r[5]), None)
print("judged dark at t =", td)
# feed per frame
fr = {}
for r in R:
    fr.setdefault(r[6], (r[0], r[1], r[3]))
seq = [v for k, v in sorted(fr.items())]
if td is not None:
    after = [v for v in seq if v[0] > td + 1.0]
    print("frames after the judgement:", len(after), "thermal share", round(np.mean([v[1] for v in after]), 3), "pattern", "".join("T" if v[1] else "C" for v in after[:40]))
    print("tilt on thermal frames", collections.Counter(v[2] for v in after if v[1]).most_common(3), "on colour frames", collections.Counter(v[2] for v in after if not v[1]).most_common(3))
w = getattr(agent, "weave_log", [])
if w:
    e = np.array([x[1] for x in w])
    print(f"swing about the lane (deg): n {len(e)}  5/25/50/75/95%: " + " ".join(f"{q:.0f}" for q in np.quantile(e, [.05, .25, .5, .75, .95])), " max |.|", np.abs(e).max())
    sp = np.array([r[4] for r in R if td is not None and r[0] > td + 2])
    print("speed after the judgement m/s 10/50/90%:", np.round(np.quantile(sp, [.1, .5, .9]), 2))
print("tracks", len(agent.tracks), "men", len(agent.men), "reports", agent.reports)
