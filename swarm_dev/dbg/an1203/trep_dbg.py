"""Why does a plain thermal man get no thermal-frame report?  Replays a patrol's first MAX_DECISIONS decisions and prints,
for every thermal-frame track at or over 0.80, the first condition of _thermal_reports that stops it.
  python trep_dbg.py AGENT_PY SEED MAX_DECISIONS T0"""
import sys, types
sys.path.insert(0, "/root/swarm_dev"); sys.path.insert(0, "/root/swarm_dev/dbg")
import numpy as np
import harness
agent_path, seed, maxd, t0 = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), float(sys.argv[4])
agent = harness.load_agent(agent_path)
mod = types.SimpleNamespace(**agent._thermal_reports.__func__.__globals__)
base = agent._thermal_reports
def dbg(frame_tracks, pose, width, height, hag):
    out = base(frame_tracks, pose, width, height, hag)
    t = agent.n / 10.0
    if t >= t0:
        for i, s, xy, box in frame_tracks:
            if s < 0.6: continue
            tr = agent.tracks[i]
            why = []
            if s < mod.TREP_SCORE: why.append("score")
            if tr.get("man") is not None: why.append("man %s" % tr.get("man"))
            if tr.get("prone_seen"): why.append("prone_seen")
            if (tr.get("dead") or (mod.TREP_DOG_BLOCK and tr.get("dogged"))) and not (mod.TREP_DOG_HITS > 0 and s >= mod.TREP_DOG_SCORE and tr.get("plain_since", 0) >= mod.TREP_DOG_HITS):
                why.append("dead/dogged (dead %s dogged %s plain_since %s)" % (tr.get("dead"), tr.get("dogged"), tr.get("plain_since")))
            if tr.get("th_hits", 0) < mod.TREP_HITS: why.append("th_hits %s" % tr.get("th_hits"))
            if mod.TREP_AFTER_ZOOM and not (tr.get("zoom_back") or tr.get("th_hits", 0) >= mod.TREP_WAIT_HITS or tr.get("runner")): why.append("no close-up back yet")
            if agent.zoom_wait is not None and agent.zoom_wait[0] == i and not (mod.TREP_NOW and tr.get("zoom_back")): why.append("close-up on its way")
            l, tt, r, b = box
            if max(b - tt, r - l) < mod.TREP_MIN_PX: why.append("small")
            if min(l, tt) < mod.TREP_EDGE_PX or r > width - mod.TREP_EDGE_PX or b > height - mod.TREP_EDGE_PX: why.append("edge")
            rng = float(np.hypot(*(xy - pose.eye[:2])))
            need = next(m for lim, m in mod.TREP_INSIDE_M if rng < lim)
            if agent._inside_by(xy) < need: why.append("inside by %.1f < %.1f (range %.0f)" % (agent._inside_by(xy), need, rng))
            if float(np.hypot(*xy)) < mod.DOCK_EXCLUDE_M: why.append("dock")
            if not (mod.MIN_REPORT_HAG_M <= hag <= mod.MAX_REPORT_HAG_M): why.append("height %.1f" % hag)
            if agent.watch is not None: why.append("watching")
            for k, M in enumerate(agent.men):
                if agent._reach_gap(M, xy) <= mod.GATE_SLACK_M: why.append("man %d could be here" % k)
            print(f"t {t:6.1f} track {i} score {s:.2f} xy ({xy[0]:.1f},{xy[1]:.1f}) th_hits {tr.get('th_hits')} zooms {tr.get('zooms', 0)} -> {'REPORTED' if any(q['track'] == i for q in out) else 'no: ' + '; '.join(why) if why else 'no: (nothing found)'}", flush=True)
    return out
agent._thermal_reports = dbg
_run = harness.run
res = _run(agent_path, seed, agent=agent, max_decisions=maxd)
print({k: res[k] for k in ("valid", "fa", "missed")})
