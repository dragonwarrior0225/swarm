---
name: sentinel-wind-route
description: 2026-12-03 v119 rejected; wind-aware sweeps v124/v126/v128 all DEAD (heard-first just moves between sweeps); v122 final +6
metadata:
  node_type: memory
  type: project
  originSessionId: 744727d2-6cd3-4ff2-b757-b358276d31e1
  modified: 2026-12-03T06:35:50.084Z
---

**v119 final (2026-12-03 06:04 UTC):** on 1102 paired night seeds v119 vs v100 = +2 (se 17.1). Selection 464: -13; UNTOUCHED 638: +15 (se 13.2; FA 50 vs 39, repeats 33 vs 23). Rejected, v100 stays live. v100 full mistake census (865 day + 1102 night theft seeds): day 105 (held 34, never zoomed 13, no_object 13, repeat 12, fence 11, not conf 10), night 272 (never zoomed 91, repeat 44, held 38, not conf 32, fence 26, no_object 17).

**Wind finding (h5_v100 hearing logs, collect99; theft.hearing_m: reach x (1 + 0.25 cos) by wind direction, x1.25 straight downwind of the drone):** night light-wind men (80% of night seeds; still 10%, strong 10%) heard the drone before any picture showed them 16% of the time when upwind of it at first hearing vs 49% when downwind; 11 of 14 heard-first misses were downwind. Timing matters more: heard-first after 180 s (cross sweep) missed 18/38, before 180 s 1/21. v100's lane heading is fixed per dock (shortest route), so the sweep direction is random w.r.t. wind.

- v123 (first sweep re-planned upwind) was STOPPED unrun: it targets the harmless early phase.
- v124 = v100 + night only: about 8 s after take-off, once the wind sector reads at least 0.3 m/s, the first sweep is re-planned with lanes across the wind, swept DOWNWIND (SP_WROUTE_K -300). The cross sweep then takes the same lanes back UPWIND (SP_WROUTE2_K 300, second sweep only), with no transit. Still air: identical to v100.
  - Precomputed park sweeps (24 = 12 headings x 2 directions) plus corner visibility live in v126/sweeps.npz (v123-v125 dirs deleted), made by the scratchpad script mk_sweeps.py. Re-plan cost is ~1-95 ms under load. **The package must include sweeps.npz.**
  - Logger: dbg/collect123.py (collect100 + hearing + wroute/wroute2). Queue c40/queue_t.txt has 1102 night seeds going to c40/f5_v124n, f6_v124 and a124n. Compare with the scratchpad script cmp124.py.
- A B-variant (both sweeps upwind) needs a ~200 m downwind transit over the park at ~180 s, which would alert half the park, so it was not tried.

- v124 STOPPED after 65 seeds (tie on 44: 10 vs 10). The drone's wind estimate (state[11]) reads 0.0 for long stretches (e.g. 150-240 s in a light wind), so the cross sweep's wind branch fired in only 2 of 14 seeds. K -300 also picked 900 m first routes. Trace tool: the scratchpad script dbg/trace_route.py (route state every 1 s). v100's first sweep ends at ~180 s, so the late phase IS the cross sweep.
- v126 = v124 + wind direction from the MEAN of all airborne readings (>= 30 decisions with est >= 0.05, mean >= 0.2 m/s) + first-sweep K -200. Unit-tested. Queue c40/queue_u.txt goes to c40/f5_v126n, f6_v126 and a126n, started 07:13 UTC.

Related: [[sentinel-standoff-plan]], [[sentinel-failure-analysis-1203]]

**Box refiner on real patrol shots (2026-12-03):** the scratchpad script replay_ref.py on 405 report close-ups (c40/ns100 = v100 rerun with collect101 on its 30 no_object seeds, reproduces v100 exactly; plus c40/n101) showed ref_a vs the raw zoom box fixed 2 and broke 2, so the refiner is worth only ~1 per 100 seeds. The remaining no_object boxes are mostly a man in FRAGMENTS: panel tables split him into head / arm / legs pieces. The judge (reports.py) unions every piece holding >= 10% of the visible pixels, but the net boxes the biggest piece. A mask-based box (gen_zoom.py can save view.objects masks) is the only real fix; worth ~+0.01-0.02 x5. ref_b (width 64, 45 ep) training as models/ref_b.

**FINAL 2026-12-03 08:50 UTC — wind routing is a dead end, do not retry.**
- v126 (same lanes back upwind): +7 (se 6.7) at 184 night seeds. Flaw: the strip where the first sweep began waits ~6 min for its 2nd look -> men arriving after the 1st pass and leaving before the last are never framed (3 of 70 seeds).
- v128 (pair planner over 48 precomputed sweeps incl. lane-end flips, v128/sweeps.npz via the scratchpad script mk_sweeps2.py; cross sweep perpendicular and upwind, first sweep's lanes along the wind): +3 (se 7.4) at 194. Late heard-first misses fell (f5: 10 -> 4) but early ones rose (1 -> 5): downwind legs let men ahead on the lane hear it first. Total heard-first is ~conserved whatever the route.
- v122 (night linger stand-off 36 m) final on all 1102: a100 -9, f5 +2, f6 +13 (FA 9 -> 22) = +6 -> dead.
