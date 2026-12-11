---
name: sentinel-night-rebuild-1206
description: "2026-12-06 - user target score > 0.8; continuing the stand-off night patrol (v208 -> v211..v213): N1 dev set, why v208 misses (score just under 0.8, bunched men), relaxed report score, larger thermal net, far renders gent2, training therm_x"
metadata:
  node_type: memory
  type: project
  originSessionId: 4f0303d0-78c2-4634-b7c0-66288019697e
  modified: 2026-12-07T08:43:38.288Z
---

User (2026-12-06): "Current score is very low. Score must be over 0.8. So reduce issues and missed men." (0.8 = at most ~74
mistakes per 2000; v100 makes 159: ~100 at night, ~59 by day.) They chose to continue the stand-off rebuild of the night patrol.

**Dev set N1** (c40/devN1.json, seeds c40/devN1_seeds.txt): natural lux mix 30 dark / 30 dim / 90 moon night theft + 50 night
empties, v100 from its own logs; never in the h1 hold-out lists. Compare: `python3 dbg/an1206/n1_cmp.py n1_v208 n1_v2xx`
(per class, misses by blocker, night total per 2000). Runner: `sh c40/run_c202m.sh JOBS P` (lines "AGENT_DIR OUT_DIR SEED").
~200 flights take ~40 min on the idle machine. Memory: 88 sims use ~280 GB; do not add big jobs beside them.

**Baselines on N1 (mistakes, 150 theft seeds):** v100 38 (missed 26, FA 12). v208 33 (missed 23, FA 10): dark 12 -> 3, dim 6 -> 8,
moon 20 -> 22; 0 FA on 50 empties; coverage 0.96-0.99 (min 0.78). v208's misses: 13 'score' (best score 0.76-0.80 on dozens
of frames, never 0.80; 11-28 px at 53-126 m), 8 taken for a reported man, 2 held. FA: 9 repeats.
- v209 (men standing together reported on ONE frame, n200/mk10.py -> night_src10.py): repeats 9 -> 6 but misses 23 -> 33
  (waiting for a frame where every member scores 0.8): worse as built; the idea needs the relaxed score first.
- Offline (dbg/an1206/relax_score.py n1_v208 0.75 3): reporting at 0.75 once 3 earlier frames were >= 0.70 gains 17 never-reported
  men and reports 32 earlier, for 3 false-alarm candidates on 200 seeds.
- Thermal nets on far val (dbg/eval_far.py, gent_val, share found at score >= 0.75 with IoU >= 0.5): thermal_h 10-14 px 19 %,
  14-20 px 60 %, 20-30 px 84 %; therm_w25 (8.7 MB, ~4.7x time) 45 % / 73 % / 88 %. Package with w25: 49.56 MB (limit 52.43).

**Running since 09:52 UTC (c40/jobs_n1_v211.txt, 600 flights):** v211 = night_src9 + relaxed score (n200/mk11.py);
v212 = v211 + therm_w25; v213 = night_src10 (together-reports) + relaxed score + therm_w25. Dirs c40/n1_v211..v213.
**Training (GPU, miner_env python - /venv/main has no torch):** models/therm_x = therm_w25 fine-tuned on c61d + c62 + gent +
gent2 (data/gent2: 1400 new night-theft seeds, 81k far frames, seeds data/gent2_seeds.txt = random new 128-bit), 14k it,
log models/therm_x.log. Then: export last.pt by hand if best.pt is the init, eval with dbg/eval_far.py on gent_val.

**2026-12-07 results.**
- N1 dev (150 night theft, v100 38 mistakes): v211 (relaxed score) 30 + 1 FA on empties; v212 (+ therm_w25) 34; v213 (together-reports
  + relaxed score + therm_w25) 30 with only 4 FA, 0 on empties. Real flights gained far less than the offline replay (men past
  the score bar were then blocked by identity). ~Half of v213's misses: men at work between the panel rows are mostly hidden
  by the tables from a low stand-off view (judge boxes 10-20 px at 50 m, 'short' / low score); they only show from close.
- Timing side by side (dbg/time_agent.py, pinned cores): worst window v100 152-155 ms, v211 78-91, v213 (w25) 230-255; 0 strikes.
- models/therm_x/last.onnx (w25 fine-tuned on gent2; best.pt is the init): far val at >= 0.75: 10-14 px 48 %, 14-20 px 80 %,
  20-30 px 90 % (w25 45 / 73 / 88), fewer false boxes; near val (c62_val) recall 0.942 vs 0.975. Not flown yet.
- **HOLD-OUT of v213 on the h1 seeds (plan c40/confirm213.json; `python3 dbg/an1204b/read_h1.py v213 v161`), complete 05:50 UTC:**
  dark 150 seeds: v100 52 -> v213 26 mistakes (missed 46 -> 22, FA 6 -> 4; -0.173 +- 0.057 /seed, z -3.0; 0 FA on 80 dark empties);
  dim 110: 25 -> 19 (z -0.9); moon 350: 59 -> 59 (missed 37 -> 50, FA 22 -> 9); 1 FA on 169 moon empties.
  TOTAL -16.2 +- 10.8 per 2000 (z -1.5): all-night rule FAILED; the DARK class passed its own bar (-13.9 +- 4.6 per 2000).
  v213 coverage 0.967-0.971 on theft seeds (min 0.66), 0.99 on empties; all landed.
  => next candidate = the night patrol on DARK nights only, v100 otherwise (expected ~-14 per 2000, score ~0.61).
- Darkness gate built: n200/mk12.py -> night_src12.py, v214 (SP_N_GATE level, 0 = off): 6 colour frames hovering at -45 right
  after take-off; brighter than the level -> handed back to the legacy patrol (works: moonlit seed -> mode legacy). The hover
  statistic reads LOWER than the legacy's in-flight one (a dim seed read 0.1325): the level must be calibrated against lux.
- Flight limit is only 5-10 m outside the fence: no stand-off from outside.

**v215 = v100 + stand-off patrol (v213) on DARK nights only** (/root/swarm_dev/v215: v214 with N_GATE default 0.13 and the
legacy's own DARK_LEVEL 0 so non-dark nights are plain v100; 48 MB). Gate calibrated on 420 night seeds
(dbg/gate_cal.py, c40/gate_cal_v214.jsonl): hover brightness is a tight function of lux; level 0.126 agrees with lux < 0.0111
on 99 % (0.13: ~99 % of dark, ~5 % of dim, 0 % of moonlit judged dark); decided at t = 13.0 s.
**CONFIRMATION h3 started 2026-12-07 06:06 UTC (676 flights, ~3 h): plan + rule c40/confirm215.json, reader
`python3 dbg/an1206/read_h3.py`** (progress only until complete). 180 never-flown dark theft seeds (v215 + v100), 100 dark
empties, sanity on 150 moonlit + 60 dim h1 seeds (must take the legacy path) + 6 day seeds. Dirs c40/h3_v215, h3_v100, h3_v215day.
If PASS: timing was already fine (v213 230-255 ms worst window); package = copy v215 to pkg/v215 (it is already a built dir with
baked defaults), `swarm model verify`, /root/submission_review/submission_v215.zip, then Submission/submission.zip
(NOTE `swarm model package` default --output is the live zip: always pass --output). Expected score ~0.61. New hotkey needed to submit.

**v215 CONFIRMATION h3: PASS (complete 2026-12-07 08:15 UTC; `python3 dbg/an1206/read_h3.py`).**
- 180 never-flown dark theft seeds: v100 62 mistakes (53 missed + 9 FA) -> v215 37 (31 + 6); -0.139 +- 0.049 /seed (z -2.8), better
  42 / worse 18; night patrol on 174 of 180. Pooled with h1's 150 dark seeds: -0.1545 +- 0.0373 (z -4.1) = -12.4 +- 3.0 per 2000.
- 100 dark empties: 0 FA, coverage 0.9885 (seed score 0.9896 vs 1.0). Moonlit sanity 150 seeds: 27 -> 23 mistakes, legacy path on all,
  same result as v100 on 130. Dim 60: 14 -> 10 (night patrol on 7). Day identity 6/6. All 676 flights landed.
- Expected score change about +0.031 (0.578 -> ~0.61).
- Package: pkg/v215 (drone_agent.py, 8 onnx incl. model_night200 = therm_w25, park.npz, loop200.npy) ->
  /root/submission_review/submission_v215.zip (sha 84a09ca475db..., 44.4 MB zipped, 49.56 MB unpacked, `swarm model verify`
  compliant + runtime smoke ok). Reproduction check of the unpacked zip on 10 seeds without SP_*: identical on 10 of 10.
  **Submission/submission.zip = v215 since 2026-12-07 08:43 UTC** (v100 backup: /root/submission_review/submission_v100.zip,
  sha 4f01f53a...). Not submitted on-chain (see [[sentinel-submissions]]). From here on: night-only work
  ([[sentinel-scope-night-only]]).
- Dev tests chained after h3 (c40/chain_e13.sh): c40/d171_day (v171: by day hover 120 s then one reversed pass; compare
  `python3 dbg/an1204b/cmp170.py d171_day`, v100 25 mistakes on the 150 day dev seeds, v170 18) and c40/dfar_v160
  (v160 with SP_DARK_LEVEL=0 = v100 + no night close-up from > 55 m, on 220 moon + 90 dim dev seeds + 50 empties, plan c40/devFar.json).
- Picture of the lines: viz/lines_day_vs_dark_night.png (viz/compare_lines.py).

**Next ideas:** hover at the park centre instead of over the dock (far holes are invisible from an end dock); loop approach
(men hear before the report); identity at the hole with same-range night-vision close-ups; night patrol on dark nights only as
a fallback (v208 dark 12 -> 3 on 30 dev seeds). Day: v170 single late pass (25 -> 18 on 150 dev seeds, unproven), bad boxes.
Related: [[sentinel-silent-patrol-1204]], [[sentinel-v170-late-pass-1205]], [[sentinel-eval-bias-lesson]]
