"""Unit test of v128's pair planner on a real seed's park: for 8 wind directions, the first sweep, the planned and the
chosen cross sweep (from the first sweep's end), timing of the plan.  python test128.py AGENT_DIR SEED"""
import sys, time, contextlib, io, math, importlib.util
sys.path.insert(0, "/root/swarm")
import numpy as np
from swarm.constants import SIM_DT
from swarm.utils.env_factory import make_env_with_initial_obs
from swarm.challenge_families.solar_patrol.task import solar_patrol_task
d, seed = sys.argv[1], int(sys.argv[2])
spec = importlib.util.spec_from_file_location("A", f"{d}/drone_agent.py"); A = importlib.util.module_from_spec(spec); spec.loader.exec_module(A)
with contextlib.redirect_stdout(io.StringIO()):
    env, obs = make_env_with_initial_obs(solar_patrol_task(seed=seed, sim_dt=SIM_DT))
for sector in range(8):
    ag = A.DroneFlightController()
    ag.reset()
    ag.route = ag._read_route(obs.get("site_map"))
    v100_first = ag.route.copy()
    frm = np.asarray(A.WIND_FROM[sector], dtype=np.float64)
    ag.wind_vec, ag.wind_reads, ag.wind_sector = frm * 2.0 * 12, 12, sector
    ag.air_n, ag.day = 1, False
    t0 = time.time()
    ag._wind_route(np.zeros(2))
    t1 = time.time() - t0
    w1 = ag.wroute
    end = ag.route[-1]
    ag.second = 1
    t0 = time.time()
    r2 = ag._second_route(np.asarray(end, dtype=np.float64))
    t2 = time.time() - t0
    toward = -frm
    L1 = float(np.hypot(*np.diff(np.vstack([[0, 0], ag.route]), axis=0).T).sum())
    L100 = float(np.hypot(*np.diff(np.vstack([[0, 0], v100_first]), axis=0).T).sum())
    print(f"wind from sector {sector} toward {np.round(toward, 2)}: first {w1[:5]} -> planned cross h{w1[5]:.0f} s{w1[6]:+.0f} ab {w1[7]:+.2f} gap {w1[8]} m |"
          f" chosen cross {ag.wroute2[:4]} | route m {L1:.0f} (v100 first {L100:.0f}) | ms {1000 * t1:.0f}/{1000 * t2:.0f}")
