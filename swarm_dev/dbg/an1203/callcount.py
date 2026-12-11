"""Fly AGENT on SEED; per decision record ms and how many times each net ran (thermal det, colour det, night colour det,
refiner, embedder) plus the agent's state. Writes a .npz with per-decision rows."""
import sys, contextlib, io, time, json
sys.path.insert(0, "/root/swarm_dev")
import numpy as np
import harness
from swarm.constants import SIM_DT
from swarm.challenge_families.solar_patrol.task import solar_patrol_task
from swarm.utils.env_factory import make_env_with_initial_obs
agent_path, seed, out = sys.argv[1], int(sys.argv[2]), sys.argv[3]
with contextlib.redirect_stdout(io.StringIO()):
    env, obs = make_env_with_initial_obs(solar_patrol_task(seed=seed, sim_dt=SIM_DT))
agent = harness.load_agent(agent_path); agent.reset()
a = getattr(agent, "_inner", agent)
cnt = {}
def wrap(obj, meth, key):
    f = getattr(obj, meth)
    def g(*args, **kw):
        t0 = time.perf_counter(); r = f(*args, **kw)
        c = cnt.setdefault(key, [0, 0.0]); c[0] += 1; c[1] += time.perf_counter() - t0
        return r
    setattr(obj, meth, g)
# find nets on the agent
for name, v in list(vars(a).items()):
    cls = type(v).__name__
    if cls in ("Detector",):
        wrap(v, "__call__", name)
    elif cls == "Refiner":
        wrap(v, "refine", name)
    elif cls == "Embedder":
        wrap(v, "embed", name)
    elif isinstance(v, (list, tuple)):
        for k, x in enumerate(v):
            if type(x).__name__ == "Detector":
                # instance __call__ is not used by x(...), so wrap the session instead
                pass
# detectors in lists: wrap their session.run
dets = getattr(a, "detectors", [])
class SessWrap:
    def __init__(self, s, key): self.s, self.key = s, key
    def run(self, *args, **kw):
        t0 = time.perf_counter(); r = self.s.run(*args, **kw)
        c = cnt.setdefault(self.key, [0, 0.0]); c[0] += 1; c[1] += time.perf_counter() - t0
        return r
    def __getattr__(self, k): return getattr(self.s, k)
for k, d in enumerate(dets):
    if d is not None and getattr(d, "session", None) is not None:
        d.session = SessWrap(d.session, "det%d" % k)
nc = getattr(a, "night_colour", None)
if nc is not None and getattr(nc, "session", None) is not None:
    nc.session = SessWrap(nc.session, "ncol")
for name, v in list(vars(a).items()):
    if type(v).__name__ in ("Refiner", "Embedder") and getattr(v, "session", None) is not None:
        v.session = SessWrap(v.session, name)
print("wrapped", sorted(set(["det%d" % k for k in range(len(dets))] + [n for n, v in vars(a).items() if type(v).__name__ in ("Refiner","Embedder")])), file=sys.stderr)
rows = []
keys = None
for step in range(1, 5000):
    before = {k: tuple(v) for k, v in cnt.items()}
    t0 = time.perf_counter(); action = agent.act(obs); ms = (time.perf_counter() - t0) * 1000
    d = {k: (v[0] - before.get(k, (0, 0.0))[0], 1000 * (v[1] - before.get(k, (0, 0.0))[1])) for k, v in cnt.items()}
    rows.append(dict(step=step, ms=round(ms, 2), tracks=len(getattr(a, "tracks", [])), men=len(getattr(a, "men", [])),
                     second=getattr(a, "second", None), linger=getattr(a, "linger", None) is not None,
                     zoom_wait=getattr(a, "zoom_wait", None) is not None, day=getattr(a, "day", None),
                     nets={k: [n, round(t, 2)] for k, (n, t) in d.items() if n}))
    obs, _r, term, trunc, info = env.step(np.asarray(action, dtype=np.float32)[None, :])
    if term or trunc: break
json.dump(rows, open(out, "w"))
print("done", len(rows), file=sys.stderr)
