---
name: sentinel-v170-late-pass-1205
description: 2026-12-05 - v170 (docked until 120 s, ONE sweep flown far end first, ends at the dock) = v100 within noise on dev (75 -> 67 mistakes / 300 theft seeds); slow / late out-and-back night lines give nothing in the probe; state of play after four failed candidates
metadata:
  type: project
---

**v170 = pkg/v100 + switches** (/root/swarm_dev/v170, run with run_queue5 + env): SP_TAKEOFF=120 (stays docked: nobody hears a docked
drone), SP_PASSES=1, SP_ROUTE_REV=1 (v100's sweep reversed: straight transit to the far end, lanes back, ends at the dock), and a
linger only with time in hand (`_slack_s`). All flights land (347-367 s), coverage 1.0, 0 FA on 60 empties.
- DEV result (c40/dev170.json = plain random natural mix: 150 day + 30 dark + 30 dim + 90 moon theft, 30 + 30 empties; v100
  from its own logs; `python3 dbg/an1204b/cmp170.py d170_a`): day 25 -> 18 mistakes (z -1.0; no "never zoomed" left by day,
  misses are held 5 + unsure 5), dark 17 -> 17, dim 14 -> 16, moon 19 -> 17; TOTAL -18.6 +- 29.3 per 2000 (z -0.64).
  => ONE late pass does as well as v100's two passes: the second sweep adds no net value, but dropping it is no clear gain.
- Probe (c40/pr2_S*): single out-and-back along the long axis with thermal sweep: slowing from 5 to 3 m/s raises seen-first
  only 47 -> 49 % (>= 2 frames) / 36 -> 40 % (>= 4 frames) and does not fit the 390 s (long lanes at 39 m spacing: 5 m/s lands
  77/90, 3 m/s 0/90). Men are heard first because the camera is not on them, not because the drone closes too fast.

**State of play (2026-12-05 09:00 UTC):** submission = v100, OFFICIAL 0.5784 (114 missed + 45 FA; local estimate matched).
Candidates since 12-03 that failed on untouched seeds: v119, v122, v141, v151 (z -1.45), v161 (-4.6 +- 8.8), v163 (-2.7 +- 9.1);
v170 dev null. Every tweak of v100 lands within ~+-10 of its 159 mistakes per 2000. Probably-real small effects: thermal
sweep on dark + dim nights only (~-10 +- 5 per 2000 pooled over two fresh tests). The leaders (median 0.80, champion 0.973)
need a different design: stand-off detection + reports before men hear, which needs far-capable models (far night close-up,
far-robust identity) - the lighthouse redesign (v200-v208, parity with v100 after one day) is the only line with headroom.

Related: [[sentinel-v161-far-wait-1204]], [[sentinel-silent-patrol-1204]], [[sentinel-eval-bias-lesson]]
