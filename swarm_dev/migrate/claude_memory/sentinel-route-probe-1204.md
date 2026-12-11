---
name: sentinel-route-probe-1204
description: 2026-12-04 geometry probe of a user-drawn route (two concentric loops along the park) vs v100 lanes - the route itself is no better; the camera tilt (-30 vs -45) is the whole effect
metadata:
  node_type: memory
  type: project
  originSessionId: 4f0303d0-78c2-4634-b7c0-66288019697e
  modified: 2026-12-04T14:50:57.250Z
---

User drew a route "1-2-3-4" on the night map: down the west side, up the east side, then an inner loop the same way.
Built as `"route": "rings"` (insets [7,19,7] m, dir +1 = way A) in my probe copy **dbg/collect_probe_r.py** (copy of the
other session's collect_probe.py + routes "v100" = v100's plan_route + second pass, and "rings"). Paired summary:
**viz/probe_pair.py DIR_BASE DIR...** (man counts as seen-before-hearing with >= 2 inside thermal frames, narrow >= 6 px,
box >= 14 px before his first hearing). Runner c40/run_probe_r.sh (60 parallel, ~15 min for 720 probes, ~30-60 s each).
Route maps: viz/probe_routes.py; patrol maps/GIFs: viz/patrol_map.py + viz/site_dump.py.

**Result, c40/probe_seeds.txt (180 seeds, 337 men), share of men shown well before they heard the drone:**
| route | tilt | day | night |
|---|---|---|---|
| v100 lanes | -45 | 41.7% | 17.8% |
| rings way A | -45 | 27.8% | 15.3% |
| rings way B | -45 | 40.0% | 17.2% |
| v100 lanes | -30 | 70.0% | 49.7% |
| rings way A | -30 | 60.6% | 52.9% (never seen 3.8% vs 10.2%) |
At equal tilt the rings are no better (night +5 men z +0.5, day -17 z -1.7). Tilt -30 vs -45 is the effect (z ~ -6.5).
But v119 (tilt -33 on lanes, full patrols) gained nothing: far first close-ups were weak and caused repeats - seeing men
earlier only pays if far thermal cues are turned into confirmed, identity-safe reports.
Probe caveats: judges every frame as thermal (v100 alternates thermal/colour at night and flies colour by day); no zoom stops.

Related: [[sentinel-wind-route]], [[sentinel-silent-patrol-1204]], [[sentinel-dark-weave-1204]]
