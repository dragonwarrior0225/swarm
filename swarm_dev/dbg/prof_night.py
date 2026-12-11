"""Where the night patrol's time goes on its slowest frames.   OMP_NUM_THREADS=2 taskset -c A,B python dbg/prof_night.py AGENT_PY SEED OUT_JSON
Flies the agent in-process, wraps the night controller's methods with timers, and records per act() the time of each."""
import json, sys, time, contextlib, io, functools
sys.path.insert(0, "/root/swarm_dev")
import numpy as np
import harness
from swarm.constants import SIM_DT
from swarm.challenge_families.solar_patrol.task import solar_patrol_task
from swarm.utils.env_factory import make_env_with_initial_obs
agent_path, seed, out = sys.argv[1], int(sys.argv[2]), sys.argv[3]
with contextlib.redirect_stdout(io.StringIO()):
    env, obs = make_env_with_initial_obs(solar_patrol_task(seed=seed, sim_dt=SIM_DT))
ep = env._solar
agent = harness.load_agent(agent_path); agent.reset()
cur = {}
NAMES = ["_see", "_associate", "_associate2", "_best_joining", "_ledger", "_choose", "_attend", "_fly", "_report", "_explained", "_one_more", "_beside", "_retreat", "_pose", "_mark", "_mop"]
wrapped = [False]
def wrap(cls):
    for n in NAMES:
        f = getattr(cls, n, None)
        if f is None:
            continue
        if isinstance(cls.__dict__.get(n), staticmethod):
            g = cls.__dict__[n].__func__
            def mk(g=g, n=n):
                @functools.wraps(g)
                def h(*a, **k):
                    t0 = time.perf_counter(); r = g(*a, **k); cur[n] = cur.get(n, 0.0) + (time.perf_counter() - t0) * 1000; return r
                return staticmethod(h)
            setattr(cls, n, mk())
        else:
            def mk(f=f, n=n):
                @functools.wraps(f)
                def h(*a, **k):
                    t0 = time.perf_counter(); r = f(*a, **k); cur[n] = cur.get(n, 0.0) + (time.perf_counter() - t0) * 1000; return r
                return h
            setattr(cls, n, mk())
    # the detector
    net = None
rows = []
step = 0
while True:
    step += 1
    night = getattr(agent, "night", None)
    if night is not None and not wrapped[0]:
        wrap(type(night)); wrapped[0] = True
        nf = night.net
        orig = nf.__call__ if hasattr(nf, "__call__") else None
        cls = type(nf)
        f0 = cls.__call__
        def call(self, *a, **k):
            t0 = time.perf_counter(); r = f0(self, *a, **k); cur["net"] = cur.get("net", 0.0) + (time.perf_counter() - t0) * 1000; return r
        cls.__call__ = call
    cur.clear()
    t0 = time.perf_counter(); action = agent.act(obs); ms = (time.perf_counter() - t0) * 1000
    extra = {}
    if night is not None:
        extra = dict(ntr=sum(1 for tr in night.tracks if not tr["dead"]), stage=night.stage)
    rows.append(dict(step=step, ms=round(ms, 2), parts={k: round(v, 2) for k, v in cur.items()}, **extra))
    obs, _r, term, trunc, info = env.step(np.asarray(action, dtype=np.float32)[None, :])
    if term or trunc or ep.outcome.end_reason or step > 4000:
        break
json.dump(rows, open(out, "w"))
ms = np.array([r["ms"] for r in rows])
print(json.dumps(dict(acts=len(rows), p50=float(np.percentile(ms, 50)), p99=float(np.percentile(ms, 99)), max=float(ms.max()))))
