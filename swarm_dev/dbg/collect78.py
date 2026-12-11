"""Per wide frame, every man inside the fence in it: his box, what he is doing (stage, reaction) and what the agent's
wide detector made of him (best detection by IoU, any class). For detector recall by pose, prone men above all.
  python dbg/collect78.py AGENT_PY SEED OUT_JSON   (dev only)"""
import json, sys, math
sys.path.insert(0, "/root/swarm_dev")
import numpy as np
import harness
from swarm.constants import SIM_DT
from swarm.challenge_families.solar_patrol import sensor_noise

G = {}
_orig = harness.make_env_with_initial_obs


def grab(task):
    env, obs = _orig(task); G["env"] = env; return env, obs


harness.make_env_with_initial_obs = grab


def iou(a, b):
    w = max(0.0, min(a[2], b[2]) - max(a[0], b[0])); h = max(0.0, min(a[3], b[3]) - max(a[1], b[1]))
    s = w * h; u = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - s
    return s / u if u > 0 else 0.0


class Spy:
    """Wraps a detector: keeps the raw detections of its last call."""
    def __init__(self, net, name):
        self.net, self.name, self.last, self.calls = net, name, None, 0
        self.session = getattr(net, "session", None)

    def __call__(self, image):
        out = self.net(image)
        self.last, self.calls = out, self.calls + 1
        return out


def main(agent_path, seed, out_path):
    agent = harness.load_agent(agent_path)
    spies = [Spy(n, f"det{k}") for k, n in enumerate(agent.detectors)]
    agent.detectors = spies
    if getattr(agent, "night_colour", None) is not None:
        agent.night_colour = Spy(agent.night_colour, "ncol")
        spies.append(agent.night_colour)
    rows, lastv = [], {}
    base = agent._act

    def act(observation):
        env = G.get("env")
        labs, view = [], None
        if env is not None and env._solar.theft is not None:
            ep = env._solar
            view = sensor_noise.shown_view(ep, "feed")
            if view is not None and view is not lastv.get("v"):
                lastv["v"] = view
                labs = [l for l in harness._labels(env, ep, view, harness._owners(ep)) if l[0] == "thief" and l[6]]
            else:
                view = None
        calls = [s.calls for s in spies]
        action = base(observation)
        if view is not None and labs:
            ep = env._solar
            ran = [s for s, c in zip(spies, calls) if s.calls > c]
            dets = ran[0].last if ran else None
            eye = np.asarray(view.eye, dtype=float)
            for kind, ident, l, t, r, b, ins in labs:
                man = ep.theft.men[ident]
                fr = man.actor.at(view.step * SIM_DT)
                best = (0.0, None)
                for d in dets or []:
                    v = iou((l, t, r, b), d[2:])
                    if v > best[0]:
                        best = (v, d)
                rows.append([round(ep.time_s, 1), int(ident), view.feed, bool(ep.theft.weather[1]),
                             round(float(r - l), 1), round(float(b - t), 1), str(fr.stage), str(man.reacting or ""),
                             bool(man.hears), round(float(math.hypot(eye[0] - fr.x, eye[1] - fr.y)), 1),
                             None if dets is None else (ran[0].name if ran else None),
                             round(best[0], 2), None if best[1] is None else int(best[1][0]),
                             None if best[1] is None else round(float(best[1][1]), 3)])
        return action

    agent._act = act
    track = {}
    res = harness.run(agent_path, seed, agent=agent, track=track)
    out = dict(seed=int(seed), night=res["night"], threats=res["threats"], valid=res["valid"], fa=res["false_alarms"],
               missed=res["missed"], verdicts=[v[3] for v in res["verdicts"]], rows=rows,
               cols=["t", "man", "feed", "night", "w", "h", "stage", "reacting", "hears", "dist", "net", "iou", "cls", "score"])
    with open(out_path, "w") as fh:
        json.dump(out, fh, default=str)


if __name__ == "__main__":
    main(sys.argv[1], int(sys.argv[2]), sys.argv[3])
