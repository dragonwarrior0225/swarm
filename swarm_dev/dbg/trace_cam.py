"""Trace the camera schedule of an agent: feed, tilt and detections per new frame.  python dbg/trace_cam.py AGENT SEED [DECISIONS]"""
import sys, json
sys.path.insert(0, "/root/swarm_dev")
import numpy as np, harness
agent = harness.load_agent(sys.argv[1])
rows = []
base = agent._look
def look(observation, state, phase):
    k = agent.frame_id
    base(observation, state, phase)
    if agent.frame_id != k:
        rows.append((agent.n, int(round(state[24])), round(float(state[8]), 1), round(float(state[25]), 2), round(float(state[3]), 1),
                     [round(float(v), 1) for v in state[0:2]], round(float(np.hypot(*state[4:6])), 1),
                     None if agent.hold_face is None else [round(float(v), 1) for v in agent.hold_face["xy"]], len(agent.tracks), len(agent.men)))
agent._look = look
res = harness.run(sys.argv[1], int(sys.argv[2]), agent=agent, max_decisions=int(sys.argv[3]) if len(sys.argv) > 3 else 900)
for r in rows:
    print(*r)
print(json.dumps({k: res[k] for k in ("night", "threats", "valid", "false_alarms", "missed", "end", "time_s")}))
print("hold_s", agent.hold_total / 10.0, "wind", agent._wind_scale(), "reports", agent.reports)
