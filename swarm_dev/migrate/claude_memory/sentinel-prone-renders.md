---
name: sentinel-prone-renders
description: Night men lying flat (hide reaction) are a detector blind spot; gen_prone.py renders them; v129 = v100 + night-only nets fine-tuned on them (2026-12-03)
metadata:
  node_type: memory
  type: project
  originSessionId: 744727d2-6cd3-4ff2-b757-b358276d31e1
  modified: 2026-12-03T09:09:48.608Z
---

Root cause found 2026-12-03: at night, most men v100 never confirms heard the drone first and took the
"hide" reaction (lie flat until the drone is out of earshot 8-30 s). Older renderers keep the drone docked, so
no training frame ever had a man lying flat.

Held-out renders of men lying flat (data/gprone_val, eval with ANY_IN=1 because render labels have inside=False):
- ncol_h (night colour): 10-25 px 7%, 25-50 px 21.5% (upright ~84%)
- zoom_h report-grade p>=0.45: 0-60 px 2.6%, 60-120 px 16.4%, 120+ px 57%
- thermal_g: 10-25 px 48% (17% read as dog), 25-50 px 54%, 50+ px 97%

Pipeline:
- renderer /root/swarm_dev/dbg/gen_prone.py SEED OUT (night only; forces hide, never calls advance)
- data/gprone (380 seeds), data/gprone_val (40)
- fine-tunes models/ncol_p, models/zoom_p, models/thermal_p (init ncol_h / zoom_h / thermal_g, + gprone)
- candidate agent /root/swarm_dev/v129 = v100 code exactly + model_night.onnx <- models/thermal_p/model.onnx and
  model_night_colour.onnx <- models/ncol_q/model_last5000.onnx (night-only nets; day identical to v100)
- eval queues c40/queue_w.txt (night theft) and c40/queue_we.txt (night empties); compare with the scratchpad
  cmp124.py using v129; FA baselines c40/f5e_v100, c40/f6e_v100

Results 12-03 (offline):
- thermal_p: lying flat 10-25 px 69->93%, 25-50 px 71->96% at 0.35; real frames equal/better, false dets 38->27.
- ncol_q (ncol_p last + gprone2, 5000 it): lying flat 25-50 px 21.5->45% at 0.5; real recall same, false dets 48->43.
- Close-up net fine-tunes (zoom_p, zoom_q) REJECTED: renders gain (60-120 px 8.6->18.8%) does not transfer; on real
  c62 close-ups recall 79.7->77.0% and no real flat gain. Renders are harder than reality (real flat 120+ px already 76%).
  The shipped close-up net is NOT the night blind spot; the wide nets were.
- data/c61b does not exist on this machine (old globs match nothing). train62 wide val ignores render labels
  (inside=False) unless --any_inside.

**v129 patrol result (12-03): REJECTED, 173 vs 172 mistakes on 704 common night seeds** (detecting lying men was not
the bottleneck; see [[sentinel-funnel-1203]]).

**Why:** night crew 2-5 mistakes per seed run 0.27-0.83 vs day 0.15-0.55; the hide reaction is the night-specific cause.
**How to apply:** apply the ship rule from [[sentinel-standoff-plan]]: paired total clearly negative and night-empty FAs
not up. Never ship int8 nets. Related: [[sentinel-failure-analysis-1203]], [[sentinel-wind-route]].
