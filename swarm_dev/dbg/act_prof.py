"""Where a slow act spends its time: per-part timings of the agent's act, without the logging collector.
  python dbg/act_prof.py AGENT_PY SEED"""
import sys, time, json
sys.path.insert(0, "/root/swarm_dev")
import harness

agent_path, seed = sys.argv[1], sys.argv[2]
agent = harness.load_agent(agent_path)
parts = ["_look", "_zoom_back", "_fly", "_buttons", "_identity", "_companions", "_near_tracks", "_linger_step",
         "_linger_fly", "_watch_step"]
acc = {}
for name in parts:
    if not hasattr(agent, name):
        continue
    f = getattr(agent, name)
    def wrap(*a, _f=f, _n=name, **k):
        t0 = time.perf_counter()
        try:
            return _f(*a, **k)
        finally:
            acc[_n] = acc.get(_n, 0.0) + time.perf_counter() - t0
    setattr(agent, name, wrap)
slow = []
base_act = agent.act
def act(obs):
    acc.clear()
    t0 = time.perf_counter()
    out = base_act(obs)
    dt = time.perf_counter() - t0
    if dt > 0.25:
        slow.append(dict(t=round(agent.n / 10.0, 1), ms=round(1000 * dt), parts={k: round(1000 * v) for k, v in acc.items() if v > 0.005},
                         tracks=len(agent.tracks), men=len(agent.men), linger=agent.__dict__.get("linger") is not None))
    return out
agent.act = act
res = harness.run(agent_path, seed, agent=agent)
print(json.dumps(dict(act_ms_p99=res["act_ms_p99"], act_ms_max=res["act_ms_max"], n_slow=len(slow))))
for s in sorted(slow, key=lambda q: -q["ms"])[:12]:
    print(s)
