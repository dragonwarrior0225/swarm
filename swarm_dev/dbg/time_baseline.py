"""This host's validator speed factor, measured the way the validator does (swarm/validator/docker/docker_evaluator_parts
/batch.py _run_baseline_calibration): the committed baseline model flies cf_autopilot type 2 on the manifest's sample
seeds, every act() after the warmup is timed, and speed_factor = local p90 / owner p90 (260.8 ms, 2 CPUs).
In-process, so there is no RPC overhead to subtract. Run pinned to 2 CPUs with the thread caps at 2:
  OMP_NUM_THREADS=2 taskset -c A,B python dbg/time_baseline.py BASELINE_DIR"""
import contextlib, importlib.util, io, json, sys, time
sys.path.insert(0, "/root/swarm")
import numpy as np
from swarm.constants import SIM_DT
from swarm.utils.env_factory import make_env_with_initial_obs
from swarm.validator.task_gen import task_for_seed_and_type
from swarm.validator.calibration.speed_factor import load_baseline_manifest, percentile

base_dir = sys.argv[1]
sys.path.insert(0, base_dir)
spec = importlib.util.spec_from_file_location("baseline_agent", base_dir + "/drone_agent.py")
mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
man = load_baseline_manifest(); meas = man["measurement"]; model = man["baseline_model"]
warm = int(meas.get("warmup_steps", 1))
ms = []
for seed in meas["sample_seeds"]:
    task = task_for_seed_and_type(SIM_DT, seed=int(seed), challenge_type=int(model["run_as_challenge_type"]),
                                  family_id=str(model["run_as_family_id"]))
    with contextlib.redirect_stdout(io.StringIO()):
        env, obs = make_env_with_initial_obs(task)
    agent = mod.DroneFlightController(); agent.reset()
    step = 0
    while True:
        step += 1
        t0 = time.perf_counter(); action = agent.act(obs); dt = (time.perf_counter() - t0) * 1000
        if step > warm: ms.append(dt)
        obs, _r, term, trunc, info = env.step(np.asarray(action, dtype=np.float32).reshape(1, -1))
        if term or trunc or step > 3000: break
    env.close()
p90 = percentile(ms, 90)
print(json.dumps(dict(samples=len(ms), p50_ms=round(percentile(ms, 50), 1), p90_ms=round(p90, 1),
                      owner_p90_ms=man["owner_compute_p90_ms"], speed_factor=round(p90 / man["owner_compute_p90_ms"], 3))))
