"""Each report of an agent on one seed with what its box really overlapped (development only): the best IoU with
every thief's and decoy's body box in the reported frame, and the frame itself saved for a look.

  python diag_reports.py AGENT_PY SEED OUT_DIR
"""
import contextlib, io, json, os, sys
import numpy as np
from harness import _owners, load_agent
from swarm.constants import SIM_DT
from swarm.utils.env_factory import make_env_with_initial_obs
from swarm.challenge_families.solar_patrol.task import solar_patrol_task
from swarm.challenge_families.solar_patrol import sensor_noise, reports, theft, coverage


def main(agent_path, seed, out_dir):
    agent = load_agent(agent_path)
    with contextlib.redirect_stdout(io.StringIO()):
        env, obs = make_env_with_initial_obs(solar_patrol_task(seed=int(seed), sim_dt=SIM_DT))
    ep = env._solar
    agent.reset()
    owners = _owners(ep)
    out = []
    os.makedirs(out_dir, exist_ok=True)
    try:
        for d in range(4000):
            action = agent.act(obs)
            n0 = len(ep.reports["log"])
            img = {"zoom": np.asarray(obs["zoom"]).copy(), "feed": None}
            obs, _r, term, trunc, info = env.step(np.asarray(action, dtype=np.float32)[None, :])
            for step, rep, verdict in ep.reports["log"][n0:]:
                view = sensor_noise.shown_view(ep, rep.image)
                boxes = reports.object_boxes(view, owners) if view is not None and view.objects is not None else {}
                W, H = (view.width, view.height) if view is not None else (640, 480)
                b = rep.box
                rb = ((b.cx - b.w / 2) * W, (b.cy - b.h / 2) * H, (b.cx + b.w / 2) * W, (b.cy + b.h / 2) * H)
                over = sorted(((round(reports._overlap(rb, bb), 3), str(k), [round(v, 1) for v in bb]) for k, bb in boxes.items()), reverse=True)[:3]
                # what the man's whole body (bolt cutters included) covers, for a thief the box was on
                ins = {str(k): bool(theft.inside(ep, k[1], view.step)) for k in boxes if k[0] == "thief"}
                hag = coverage.height_above_ground(env, ep, view.eye) if view is not None else None
                rec = dict(t=round(ep.time_s, 1), verdict=verdict, image=rep.image, box=[round(v, 1) for v in rb], overlaps=over,
                           inside=ins, hag=round(float(hag), 1) if hag is not None else None, info=agent.report_info[-1] if agent.report_info else None)
                out.append(rec)
                np.save(os.path.join(out_dir, f"seed{seed}_t{int(ep.time_s)}_{verdict}.npy"), img["zoom"])
            if term or trunc or ep.outcome.end_reason:
                break
    finally:
        env.close()
    print(json.dumps(dict(seed=int(seed), reports=out), default=str), flush=True)


if __name__ == "__main__":
    main(sys.argv[1], int(sys.argv[2]), sys.argv[3])
