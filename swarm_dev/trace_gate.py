"""Why a thief seen by the wide detector was never zoomed: per thief, count blocking gates (development only)."""
import sys, collections, numpy as np, contextlib, io
import harness
from harness import make_env_with_initial_obs, solar_patrol_task, SIM_DT, sensor_noise, _owners, _labels
A = sys.modules  # noqa
seed = int(sys.argv[1]); agent_path = sys.argv[2] if len(sys.argv) > 2 else "agent_v5.py"
agent = harness.load_agent(agent_path); import inspect; mod = inspect.getmodule(type(agent)) or __import__("types").SimpleNamespace(**type(agent).act.__globals__)
def iou(a,b):
    w=max(0,min(a[2],b[2])-max(a[0],b[0])); h=max(0,min(a[3],b[3])-max(a[1],b[1])); s=w*h
    return s/((a[2]-a[0])*(a[3]-a[1])+(b[2]-b[0])*(b[3]-b[1])-s+1e-9)
cur = {"labels": []}
stats = collections.defaultdict(collections.Counter)
orig_det = agent.detectors
class Wrap:
    def __init__(s, d): s.d = d
    def __call__(s, img):
        out = s.d(img); cur["dets"] = out; return out
agent.detectors = tuple(Wrap(d) for d in orig_det)
orig_z = agent._zoomable
def reason(tr, xy):
    if tr["reported"]: return "reported"
    if tr.get("zooms", 0) >= mod.MAX_ZOOMS_PER_TRACK: return "track_zoom_cap"
    if agent.zoom_wait is not None: return "zoom_wait"
    if agent.report_req is not None: return "report_req"
    if agent.zooms_left <= 0: return "no_zooms"
    if agent.fence is not None:
        if not bool(mod._inside(agent.fence, xy[None])[0]) and float(mod._edge_distance(agent.fence, xy[None])[0]) > mod.FENCE_SLACK_M: return "outside_fence"
    for o in agent.tracks:
        if o is not tr and o["reported"] and float(np.hypot(*(o["xy"] - xy))) < mod.REPEAT_GATE_M: return "repeat_gate"
    return "ok"
calls = []
HAGS = []
def z(tr, xy):
    calls.append((tr, xy, reason(tr, xy))); return orig_z(tr, xy)
agent._zoomable = z
with contextlib.redirect_stdout(io.StringIO()):
    env, obs = make_env_with_initial_obs(solar_patrol_task(seed=seed, sim_dt=SIM_DT))
ep = env._solar; agent.reset(); agent._zoomable = z; owners = _owners(ep); last = None
agent.detectors = tuple(Wrap(d) for d in orig_det) if not isinstance(agent.detectors[0], Wrap) else agent.detectors
for d in range(4000):
    view = sensor_noise.shown_view(ep, "feed")
    newv = view is not None and view is not last
    labs = [l for l in _labels(env, ep, view, owners) if l[0] == "thief" and l[6]] if newv else []
    last = view; cur["dets"] = None; calls.clear()
    st = np.asarray(obs["state"]); hag_before = None
    action = agent.act(obs)
    if labs and cur["dets"] is not None:
        H = obs["rgb"].shape[0] if agent.day else obs["thermal"].shape[0]
        for l in labs:
            m = [x for x in cur["dets"] if x[0] == 0 and iou(x[2:6], l[2:6]) > 0.3]
            S = stats[l[1]]
            S["frames"] += 1
            if not m: S["no_det"] += 1; continue
            b = max(m, key=lambda x: x[1])
            if b[1] < mod.CAND_SCORE: S["below_cand"] += 1; continue
            if agent.day and (b[3]+b[5])/2 < mod.DAY_MIN_V*H: S["upper_frame"] += 1; continue
            # find the zoomable call for this detection: the track nearest its ground point
            S["passed_det"] += 1
            if not calls:
                hag = float(obs["state"][mod.HEIGHT]) - agent.terrain.at(np.asarray(obs["state"][mod.POSITION], dtype=float), update=False)
                gp = mod.ground_point(obs["state"], (b[2]+b[4])/2, (b[3]+b[5])/2, obs["rgb"].shape[1] if agent.day else obs["thermal"].shape[1], H, mod.COLOUR_VFOV_DEG if agent.day else mod.THERMAL_VFOV_DEG, agent.terrain)
                import harness as _h
                true_h = _h.coverage.height_above_ground(env, ep, tuple(env._getDroneStateVector(0)[0:3]))
                S["fail_" + ("ground_none" if gp is None else ("hag_low" if hag < mod.MIN_REPORT_HAG_M else ("hag_high" if hag > mod.MAX_REPORT_HAG_M else "other")))] += 1
                S.setdefault("hags", []) if False else None
                HAGS.append((round(ep.time_s), int(obs["state"][mod.PHASE]), round(hag,1), [round(float(v)) for v in obs["state"][0:2]]))
                continue
            S["calls"] += 1
            S.update(r for _t, _x, r in calls[-1:])
    obs, _r, term, trunc, info = env.step(np.asarray(action, dtype=np.float32)[None, :])
    if term or trunc or ep.outcome.end_reason: break
print(seed, "day" if agent.day else "night", "valid", ep.outcome.valid_reports, "/", ep.outcome.threats)
for k, S in stats.items(): print("  thief", k, dict(S))
print("  est_hag,true_hag samples", HAGS[::2])
env.close()
