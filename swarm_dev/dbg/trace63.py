"""Per main frame: every thief's truth (where, hears, reacting) and what the agent has on him (detection, track, man).
  python dbg/trace63.py AGENT_PY SEED [DECISIONS] [T_FROM] [T_TO]   (development only)"""
import json, sys, math
sys.path.insert(0, "/root/swarm_dev")
import numpy as np
import harness
from swarm.challenge_families.solar_patrol import sensor_noise
from swarm.constants import SIM_DT

G = {}
_orig = harness.make_env_with_initial_obs
def grab(task):
    env, obs = _orig(task); G["env"] = env; return env, obs
harness.make_env_with_initial_obs = grab
agent_path, seed = sys.argv[1], int(sys.argv[2])
limit = int(sys.argv[3]) if len(sys.argv) > 3 else 4000
t_from = float(sys.argv[4]) if len(sys.argv) > 4 else 0.0
t_to = float(sys.argv[5]) if len(sys.argv) > 5 else 1e9
agent = harness.load_agent(agent_path)

def iou(a, b):
    w = max(0.0, min(a[2], b[2]) - max(a[0], b[0])); h = max(0.0, min(a[3], b[3]) - max(a[1], b[1]))
    s = w*h; u = (a[2]-a[0])*(a[3]-a[1]) + (b[2]-b[0])*(b[3]-b[1]) - s
    return s/u if u > 0 else 0.0

orig_look = agent._look
last = {"v": None}
def look(observation, state, phase):
    k = agent.frame_id
    orig_look(observation, state, phase)
    env = G["env"]; ep = env._solar
    if agent.frame_id == k or ep.theft is None or not (t_from <= ep.time_s <= t_to):
        return
    view = sensor_noise.shown_view(ep, "feed")
    if view is None or view is last["v"]:
        return
    last["v"] = view
    labs = {l[1]: l for l in harness._labels(env, ep, view, harness._owners(ep)) if l[0] == "thief"}
    pos = np.asarray(env.pos[0][:2]) - ep.dock_position[:2]
    parts = []
    for n, man in enumerate(ep.theft.men):
        fr = man.actor.at(view.step * SIM_DT)
        if fr.index < 0:
            continue
        xy = np.array([fr.x - ep.dock_position[0], fr.y - ep.dock_position[1]])
        inside = bool(ep.theft.site.holds(fr.x, fr.y))
        if not inside and n not in labs:
            continue
        d = float(np.hypot(*(xy - pos)))
        s = f"m{n} {d:4.0f}m {'in ' if inside else 'out'} {'H' if man.hears else '-'}{(man.reacting or '-')[:4]:4s} {str(fr.stage)[:14]:14s}"
        if n in labs:
            l = labs[n]; box = l[2:6]
            s += f" box {l[5]-l[3]:3.0f}px"
            best = None
            for i, tr in enumerate(agent.tracks):
                f = tr.get("frame")
                if tr["last_frame"] == agent.frame_id and f is not None:
                    v = iou(f["box"], box)
                    if v > 0.1 and (best is None or v > best[0]):
                        best = (v, i, tr)
            if best is not None:
                v, i, tr = best
                err = float(np.hypot(*(np.asarray(tr["xy"]) - xy)))
                s += f" trk{i} sc {tr['seen'][0]:.2f} iou {v:.2f} err {err:4.1f}m man {tr.get('man')} z{tr.get('zooms', 0)}{' dead' if tr.get('dead') else ''}{' U' if tr.get('unsure') else ''}"
            else:
                s += " (no track)"
        parts.append(s)
    if parts:
        feed = "T" if view.feed == "thermal" else "C"
        hold = "" if getattr(agent, "hold_face", None) is None else " HOLD"
        print(f"{ep.time_s:6.1f} {feed}{float(state[8]):4.0f} v{float(np.hypot(*state[4:6])):.1f}{hold} men {len(agent.men)} | " + " | ".join(parts), flush=True)
agent._look = look
res = harness.run(agent_path, seed, agent=agent, max_decisions=limit)
print(json.dumps({k: res[k] for k in ("night", "threats", "valid", "false_alarms", "missed", "end", "time_s")}))
