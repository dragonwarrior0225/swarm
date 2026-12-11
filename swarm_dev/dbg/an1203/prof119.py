"""Fly AGENT on SEED; profile decisions A..B with cProfile and log per-decision ms + agent state for the slow ones."""
import sys, contextlib, io, time, cProfile, pstats
sys.path.insert(0, "/root/swarm_dev")
import numpy as np
import harness
from swarm.constants import SIM_DT
from swarm.challenge_families.solar_patrol.task import solar_patrol_task
from swarm.utils.env_factory import make_env_with_initial_obs
agent_path, seed, A, B = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4])
with contextlib.redirect_stdout(io.StringIO()):
    env, obs = make_env_with_initial_obs(solar_patrol_task(seed=seed, sim_dt=SIM_DT))
agent = harness.load_agent(agent_path); agent.reset()
pr = cProfile.Profile()
slow = []
for step in range(1, B + 1):
    if step == A: pr.enable()
    t0 = time.perf_counter(); action = agent.act(obs); ms = (time.perf_counter() - t0) * 1000
    if step >= A:
        a = getattr(agent, "_inner", agent)
        slow.append((round(ms, 1), step, len(getattr(a, "tracks", [])), len(getattr(a, "men", [])), getattr(a, "homing", None),
                     getattr(a, "second", None), getattr(a, "linger", None) is not None, getattr(a, "zoom_wait", None) is not None))
    obs, _r, term, trunc, info = env.step(np.asarray(action, dtype=np.float32)[None, :])
    if term or trunc: break
pr.disable()
slow.sort(reverse=True)
print("slowest decisions (ms, step, tracks, men, homing, second, linger, zoom_wait):")
for s in slow[:12]: print("  ", s)
st = pstats.Stats(pr); st.sort_stats("cumulative"); st.print_stats(25)
