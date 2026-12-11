---
name: sentinel-dark-nights
description: Unbiased 2026-12-03 finding - v100 night mistakes by moon light (dark nights = 8% of seeds, ~38% of all mistakes), honest verdict on v119/v122/v129/v140 by lux class, what does NOT fix dark nights, tools
metadata:
  type: project
---

Measured on all 1102 night theft seeds with v100 logs (never used to tune v100), moon lux straight from the seed
(`python dbg/an1203/moon_all.py > c40/moon_lux.json`; wind.seeded_sun(seed, park.NIGHT_SHARE) + camera.moon_lux, no world built).

**v100 by moon light** (`dbg/an1203/v100_by_lux.py`): dark (lux < 0.0111, 212 seeds) 0.439 mistakes/seed; dim (0.0111-0.0226,
221) 0.262; moonlit (>= 0.0226, 669) 0.181. Missed per man by lux decile: 24.9%, 14.9, 12.0, 13.0, 7.5, 5.2, 8.6, 3.8, 4.8,
6.7 (day ~4.5%). The darkest 40% of nights hold 131 of 204 missed night men; bringing them to the moonlit rate would save
~30 mistakes per 2000 seeds (x5 +0.075) - the largest located bucket.
- Causes per seed dark / dim / moonlit: never zoomed .175 / .095 / .049; not confirmed .080 / .041 / .009 (the 7x night-vision
  close-up also fails far more on dark nights); held .071 / .036 / .022; no_object FA .042 / .009 / .009; repeats .024 /
  .009 / .055 (repeats are a MOONLIT problem).
- The agent can tell: colour-frame mean brightness < 0.155 (v139's SP_DARK_LEVEL on 6 frames) switches exactly at lux ~0.0115.
- Funnel logs (fn_v100, 33 dark + 32 dim seeds): dark missed men were in >= 4 colour frames 29 of 33 times (invisible there)
  but in 0 thermal frames 11 / 1-3 frames 7; got men had >= 4 thermal frames 41 of 44.

**What does not fix it (so far):**
- v119 (thermal tilt -33): dark -0.057 +- 0.035/seed, dim +0.032, moonlit +0.010 -> total +0.7 +- 5.5 per 2000 (null).
- v140/v141 on unseen seeds, complete run: dark -4.1 +- 3.7, dim +1.0 +- 3.4, moonlit +14.7 +- 5.3 per 2000 (thermal-frame reports and the
  other v130+ rules add repeats on moonlit nights and gain nothing measurable on dark ones).
- Arm B's dark feed (thermal 3 frames in 4) + look-ahead vs arm A on 31 dark seeds: +4 +- 4.3 (no sign of a gain).
- Geometry sim `dbg/an1203/scan_sim.py DIRS PERIOD LUX_MAX` (same paths, heading swung +-20/35/45 deg): of 28 never-zoomed
  dark/dim men, 16 have no thermal frame while the drone moves; +-45 deg at 6 s period leaves 13, at 3 s period 8. They are
  not just beside the lane: the drone is not near them while they are inside (or they have already heard it).

**Honest evaluation tools:** `strat_by_lux.py CAND_DIRS new|dev|all` (stratified vs v100 inside each lux class),
`attr_unseen.py CAND_DIRS [RESTRICT] new|dev|all` (weighted verdicts/repeats by report path). v119 has logs on ALL 1102
night theft seeds (a119n, f5_v119n, f6_v119): use it as the null control (m-stratum -0.47/seed, c-stratum +0.12/seed, total 0).
Fresh untouched seeds: seedpool/new8000.txt (+ .tsv profiles).

**How to apply:** a dark-night change must be gated on darkness (identical to v100 elsewhere, so only the ~430 dark+dim
theft seeds + their empties need running) and judged with [[sentinel-eval-bias-lesson]] rules. A candidate idea not yet
built: detect and approach men from the thermal camera at long range on dark nights (far thermal frames only as cues,
reports still by near close-up or thermal frame with a strict place hold). Related: [[sentinel-night-arms-1203]].
