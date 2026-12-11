"""The drone's last seconds before a patrol ends: position, what the agent was flying for, the fence distance.
  python dbg/limit_trace.py AGENT_PY SEED"""
import sys, json
sys.path.insert(0, "/root/swarm_dev")
import numpy as np
import harness

agent_path, seed = sys.argv[1], sys.argv[2]
agent = harness.load_agent(agent_path)
log = []
base = agent._act
def act(obs):
    out = base(obs)
    st = np.asarray(obs["state"], dtype=float)
    xy = st[0:2]
    wp = agent.route[agent.waypoint] if agent.route is not None and agent.waypoint < len(agent.route) else None
    log.append(dict(t=round(agent.n / 10.0, 1), xy=[round(float(v), 1) for v in xy],
                    inside=round(float(agent._inside_by(np.asarray(xy))), 1) if agent.fence is not None else None,
                    linger=agent.__dict__.get("linger") is not None, watch=agent.__dict__.get("watch") is not None,
                    homing=agent.homing, wp=None if wp is None else [round(float(v), 1) for v in wp], wpi=agent.waypoint,
                    act=[round(float(v), 2) for v in out[:4]], nroute=len(agent.route) if agent.route is not None else 0,
                    rr=agent.__dict__.get("reroutes")))
    return out
agent._act = act
res = harness.run(agent_path, seed, agent=agent)
print(json.dumps({k: res[k] for k in ("end", "landed", "coverage", "missed", "false_alarms")}))
for e in log[-60::3]:
    print(e)
print("route", [[round(float(a), 1) for a in p] for p in agent.route])
print("fence", [[round(float(a), 1) for a in p] for p in agent.fence])
