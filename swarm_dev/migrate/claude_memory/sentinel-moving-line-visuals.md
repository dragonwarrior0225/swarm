---
name: sentinel-moving-line-visuals
description: "How to draw the drone's 'moving line' (patrol path) for the user - which viz script fits which log type, where the v228 night pictures are, render gotchas"
metadata:
  node_type: memory
  type: reference
  originSessionId: 4e01fe7a-ae4f-4bfd-bef3-57cacf556f72
  modified: 2026-12-08T08:48:26.510Z
---

The user asks to "see the moving line visually" (= the drone's patrol path on the park map). Tools in /root/swarm_dev/viz:

- `night_line.py OUT_PREFIX [gif|frames [empty|lone|crew]]` (2026-12-08) - night stand-off patrol (collect202 logs, v208+):
  three-night map + one GIF per night with the thermal camera's view fan. Seeds are fixed at the top of the script.
  Made for v228: viz/night_line_v228.png, viz/night_line_v228_{empty,lone,crew}.gif (flights from c40/k228_e, c40/k228_t).
- `night_line_v100.py OUT_PREFIX [gif|frames [KEY]]` (2026-12-08) - the same three nights as v100 flies them (lane patrol):
  viz/night_line_v100.png, viz/night_line_v100_{empty,lone,crew}.gif. Needs logs from
  `viz/fly_line.py AGENT_PY SEED OUT_JSON` (miner_env python; collect130 + `poses` every 0.5 s on any night, empty too:
  drone, height over ground, last shown feed/zoom view). v100 flights of the three seeds: c40/viz100n/.
- `v233_line.py OUT_PREFIX [frames|gif A|B|C]` (2026-12-08) - v228 vs v233 on 3 dev crew nights (c40/dcrew_v228/v233):
  full map + crew zoom with thermal detections coloured by truth (reported thief blue, missed orange, other grey; numbers
  = identity, because no 5 validated distinct hues exist), stations, false alarms; GIF = v233 night A whole park + zoom.
  Out: viz/v233_vs_v228.png, viz/v233_line_A.gif.
- `patrol_map.py LOG SITE OUT` - legacy lane patrol only (needs `reads` in the log: collect130/150).
- `compare_lines.py OUT.png` - day vs dark night v100 vs v215 (see [[sentinel-night-rebuild-1206]]).
- Site map for a seed: `/root/swarm/miner_env/bin/python viz/site_dump.py SEED viz/site_SEED.json` (40-120 s per seed when
  the machine is loaded).

Gotchas: empty-night collect202 logs have NO `timeline` - take the drone path from `nframes[i].eye` (every 0.5 s, from
t = 10 s). Stages in `nframes[i].stage`: lighthouse -> loop -> mop -> home; stand-off = `hole` + `retreat` events in `nlog`.
A GIF takes ~5 min under load: check stills first (`frames` mode), then run the three GIFs as parallel processes.
Thermal camera: 45 deg diagonal, 640x512 (half width 17.9 deg, half height 14.5 deg).

v100 night pattern as logged (12-08): lanes 24.4 m apart at 17 m over the ground, camera 45 deg down, thermal and colour
wide frames shown in turn; after a sweep it starts another while time lasts (MAX_PASSES 8): on this park the next sweep is
the same lanes reversed, so sweeps lie on top of each other (drawn wide/light then thin/dark); 15-40 zoom close-ups a flight.
Same three seeds: v100 lone thief missed (close-up only while he was outside the fence), crew 3/3 at 95/110/138 s from
23-31 m; v228 lone reported at 141 s from 60 m, crew by 88 s from 45-48 m. See [[sentinel-night-candidate-1207]] for the
caveat that v215's legacy-mode night flights are not flight-identical to v100.
