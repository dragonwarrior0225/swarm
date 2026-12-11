"""Fly a Sentinel agent in-process, time every act(), and judge the times the way the validator does
(swarm/validator/docker/docker_evaluator_parts/rpc.py + swarm/validator/calibration/judge.py):
  - decision 1 has its own budget (FIRST_STEP_BUDGET_REF_SEC 2.0 s, hard cap 3.0 s);
  - every later decision shares its camera frame's window with the other decisions of that window (decisions 2..,
    window = (step - 1) // 5, 500 ms of baseline-equivalent compute per window); normalized = ms / speed_factor;
  - a decision whose normalized time is over what its window has left is a strike (the validator retries once with the
    same observation; a second slow reply hovers); 15 strikes or 3 hard-cap hits (2.0 s ref) fail the seed.
Here the agent's reply is always used (the patrol is the one it flies when nothing is cut), so the count says how
often the validator WOULD have cut it, assuming a retry costs the same as the first call.
  OMP_NUM_THREADS=2 taskset -c A,B python dbg/time_agent.py AGENT_PY SEED SPEED_FACTOR [OUT_JSON]"""
import json, os, sys, time
sys.path.insert(0, "/root/swarm_dev")
import numpy as np
import harness
from swarm.constants import SIM_DT
from swarm.challenge_families.solar_patrol.task import solar_patrol_task
from swarm.utils.env_factory import make_env_with_initial_obs
import contextlib, io

agent_path, seed, sf = sys.argv[1], int(sys.argv[2]), max(1.0, float(sys.argv[3]))
out = sys.argv[4] if len(sys.argv) > 4 else None
WINDOW, BUDGET, FIRST, CAP = 5, 0.500, 2.0, 2.0
with contextlib.redirect_stdout(io.StringIO()):
    env, obs = make_env_with_initial_obs(solar_patrol_task(seed=seed, sim_dt=SIM_DT))
ep = env._solar
agent = harness.load_agent(agent_path); agent.reset()
ms = []
step = 0
while True:
    step += 1
    t0 = time.perf_counter(); action = agent.act(obs); ms.append((time.perf_counter() - t0) * 1000)
    obs, _r, term, trunc, info = env.step(np.asarray(action, dtype=np.float32)[None, :])
    if term or trunc or ep.outcome.end_reason or step > 4000: break
strikes = hard = 0; worst = []; used = {}; strike_steps = []
for i, m in enumerate(ms, start=1):
    norm = m / 1000.0 / sf
    if i == 1:
        if norm > FIRST: strikes += 1; strike_steps.append(i)
        continue
    w = (i - 1) // WINDOW
    left = BUDGET - used.get(w, 0.0)
    if m / 1000.0 >= CAP * sf + 0.05: hard += 1
    if norm > left:
        strikes += 1; strike_steps.append(i)
    else:
        used[w] = used.get(w, 0.0) + norm
win = sorted(used.values())
res = dict(seed=str(seed), night=bool(env._sun.night), decisions=len(ms), speed_factor=sf,
           act_ms_p50=round(float(np.percentile(ms, 50)), 1), act_ms_p99=round(float(np.percentile(ms, 99)), 1),
           act_ms_max=round(max(ms), 1), window_ms_max=round(1000 * max(win), 1) if win else 0.0,
           strikes=strikes, hard_caps=hard, fails_seed=strikes >= 15 or hard >= 3, strike_steps=strike_steps[:40],
           threats=len(ep.theft.men) if ep.theft is not None else 0, sim_s=round(ep.time_s, 1))
print(json.dumps(res))
if out:
    json.dump(dict(res, ms=[round(x, 2) for x in ms]), open(out, "w"))
