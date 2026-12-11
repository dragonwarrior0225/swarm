---
name: sentinel-night-arms-1203
description: 2026-12-03 evening - v141 shipped 21:04 then REVERTED to v100 at 22:05 UTC (gain was an evaluation artefact); night candidates v140 (arm A) / v139 (arm B, dropped) / v141 (day-gated), stratified two-arm evaluation (queue_x140, cmp_strat.py), FAR_NOW rejected, day findings (lone-thief misses, gather contamination, top-model gap by crew size)
metadata:
  type: project
---

Continues [[sentinel-funnel-1203]] (same user request: analyse v100, find why it stalls, ship the best, x5 > 0.8).

**Rejected / settled this evening**
- FAR_NOW (v135: report far night close-ups at once, keep no look) is HARMFUL: 62 night theft seeds missed 2 (v100 8) but
  FA 14 (v100 7); 11 of 13 repeats followed a far-now first report. Default off from v137 on.
- v134 day MULTI (side boxes of a close-up) FINAL on all 207 candidate day seeds: 39 vs 36 mistakes (+3 +- 3.6), extra
  reports 73/73 valid but no man gained -> off by day (v141 adds SP_MULTI_DAY=0 gate via self._multi()).
- v135 day == v134 day on 20 check seeds; 74 day empties 0 FA.

**Agents (all in /root/swarm_dev, do not edit while queued)**
- v137 = v135 with FAR_NOW off; v138 = v136 with FAR_NOW off (only stepping stones).
- v140 = ARM A = v137 + TREP_NOW + thermal report allowed on dead/dogged tracks after 3 plain thermal frames >= 0.85 since
  the animal reading (SP_TREP_DOG_HITS) + TREP_SCORE 0.80 (was 0.85; precision 0.80-0.85: 348 valid / 4 bad boxes).
- v139 = ARM B = arm A + look-ahead 28 m (SP_LOOK_AHEAD) + dark-night feed C,T,T,T (SP_DARK_RUN/SP_DARK_LEVEL).
  `diff v140 v139` = 47 lines (flight/sensing only). Patch script dbg/an1203/patch139.py.
- v141 = v140 + MULTI off by day. Day regression vs v100: queue c40/queue_d141.txt -> c40/d141 (50 mistake + 50 clean day
  theft seeds), c40/d141e (20 day empties); expected identical verdicts except the early-report rule.

**Evaluation (started 18:53 UTC): c40/queue_x140.txt (2498 lines, both arms on the same seeds)**
- Dirs a140n/f5_v140n/f6_v140n/f5e_v140n/f6e_v140n and the same with 139. Order is STRATIFIED by v100's result on the seed
  (cycle of 8 = 3 mistake seeds + 3 clean + 2 empties; population m 221 / c 881 / e 147 night seeds), 7 known problem
  seeds first (c40/smoke140.txt, excluded from estimates). Builder dbg/an1203/mk_queue140.py.
- Read with `python dbg/an1203/cmp_strat.py CAND_DIRS [OTHER_DIRS]`: per-stratum paired difference, weighted change in
  mistakes per 2000 seeds with its standard error (weights 400*p_m, 400*(1-p_m), 600 empties), x5 change. Check on v133
  (156 theft + 24 empties): -36 +- 27 per 2000 (x5 +0.09 +- 0.07; most of the error is the 24 empties). Plain paired
  tables: scratchpad/dbg an1203 cmp132.py, attr133.py.
- Stratifying halves the seeds needed (mistake seeds carry the variance); an unstratified sample needs ~600+ night seeds.

**Night facts found today (not in the funnel note)**
- Some men are invisible in the 7x infrared close-up (clothing reflects like the ground: seed 10054149, a 78x203 px truth
  box read "dog 0.4 / person 0.0"); failures repeat per man; only thermal confirms them.
- Thermal person-box precision by score (579 night seeds, 10-24 m up): >=0.85 2929 valid / 5 bad; 0.80-0.85 348 / 4;
  0.75-0.80 218 / 11; 0.70-0.75 163 / 14; 0.60-0.70 177 / 96. Non-thief runs with 2 hits >= 0.70: 0.
- TREP blockers: close-up on its way; dead / dogged tracks (4/118 missed men of fn_v119); fence deferral then lost.

**Day facts (v100, a100 + f5_v100, 865 day theft seeds)**
- By crew size, mistakes/seed: day 0.042 / 0.147 / 0.211 / 0.279 / 0.545 (crew 1..5), night 0.092 / 0.272 / 0.413 / 0.804 /
  0.833; top model 0.028 / 0.07 / 0.11 / 0.15 / 0.38. Per-man miss rate is nearly flat in crew size (day 0.04-0.05, night
  0.07-0.10): most misses are NOT identity; the top model is about crew size x 0.03 with ~no repeats (7 FA in 2000 seeds).
- 15 day lone-thief misses: 5 inside <= 15 s (bolted on stepping in), 2 runners never zoomed, 3 never seen though inside
  3-5 min (site revisit time ~200 s; man arrives after the pass, hears the drone at ~45 m on the next and runs), 4 weak /
  half-hidden close-ups (cutting cable under a table; one on a "dead" track), 1 deferred at the fence despite 4 good looks.
- Day bad boxes cost double (FA + the man then "held" as that report): 16 no_object FAs, 12 of them in crew-2 seeds.
- Gather contamination: looks gathered for a reported man sometimes come from a mate (accepted at d < 1.0 within
  GATHER_NEAR_M; chains follow at d < 0.25). 14 of 26 day men lost to wrong holds had a look in the held man's file
  (11 via held tracks, 3 via the reporter's track), but 7 of the 14 were wrongly held BEFORE that; expected gain of a
  stricter gather rule ~3-6 men per 865 day seeds -> not worth an evaluation. Tool dbg/an1203/gather_audit.py, gather_audit2.py.
- Holds by look distance and time gap (10022 decisions): only one cell favours reporting (day, d >= 1.0 within 3 s: 2 right
  vs 11 wrong holds); worth ~1 mistake per 865 seeds. Identity thresholds stay saturated.
- 20 of 32 missed day men (funnel logs) had >= 2 plain wide frames (>= 0.8, IoU >= .5) but nearly all are identity holds or
  bad-box men; a day wide-frame report path has no identity information and was not built.

**Harness traps**
- Foreground `sleep N` chained before other commands is blocked: wait with `until <check>; do sleep 10; done`.
- A killed sim counts as finished for run_queue4.sh; re-run the queue to redo seeds without a JSON.

**REVERTED 2026-12-03 22:05 UTC: Submission/submission.zip = v100 again** (sha 4f01f53a..., `swarm model verify` compliant).
The ship evidence below was WRONG. Cause: see [[sentinel-eval-bias-lesson]]. The first ~200 lines of every night queue since
16:37 (x133n -> x135n -> x140a "v133-finished first") were the seeds whose logs I read while writing the v135-v140 rules.
- Arm A (v140 = v141 at night) at 22:00 UTC, strata by v100's result: mistake seeds (221, ALL done) 272 -> 152 (-0.543/seed);
  clean seeds started by v133 (131) 7 mistakes (0.053/seed); clean seeds never touched before (182 done of 750) 38 mistakes
  (0.209/seed, 20 of them repeats); empties 146, 0 FA.
- Honest reading at 22:00 (unseen seeds only, a third of the clean seeds): about +27 +- 15 per 2000; the complete run
  below says +11.6 +- 7.3 (x5 ~0.61 -> ~0.58): not better, probably a little worse. The big gain on v100's mistake seeds is
  mostly regression to the mean (a different trajectory re-rolls v100's bad luck), paid back on the clean seeds.
- With v119 as control on the same unseen seeds (v119 = the base of v130+; on all 1102 seeds v119 - v100 = +0.7 +- 5.5):
  v140 - v119 = missed -8, FA +23 per 2000 (repeats 47 vs v100's 16: 18 after a thermal-first report = 14% of the 131
  thermal-reported men per 2000 get reported again; look-vs-look repeats 27 vs 16 because of the extra close-ups).
  Every other candidate also looked ~19 per 2000 better on the first ~200 queue lines (v119 -18, v122 -20, v129 -18): that
  sample is lucky for anything that is not v100, on top of the tuning.
- FINAL (run complete 23:33 UTC, all 1249 night seeds): mistake seeds 268 -> 147, clean seeds (877) 0 -> 127 (missed 50,
  FA 77), empties 0 FA in 147 -> **+1.8 +- 8.3 per 2000 over everything (x5 0.606 vs 0.610)**; on the 932 untouched theft
  seeds **+11.6 +- 7.3** (missed 74.5 -> 65.4, FA 24.7 -> 45.7 per 2000; repeats 34.5 vs 16.3). The mid-run figure "+27" was
  the same thing with a third of the clean seeds. By moon light on untouched seeds: dark -4.1 +- 3.7, dim +1.0 +- 3.4,
  moonlit +14.7 +- 5.3 (all seeds: dark -6.9 +- 3.1, moonlit +11.3 +- 4.7) -> the v130+ package is harmful on moonlit
  nights and at best slightly useful on dark ones; a darkness-gated copy would be worth ~+0.01 x5 and would need ~1000
  fresh dark theft seeds x 2 agents to prove. Not built.
- So NOTHING from v130-v141 (thermal-frame reports, keep rule, no-look identity, MULTI, TREP_NOW ...) is proven; treat every
  "gain" line below and in [[sentinel-funnel-1203]] (v133 -9 on 156 seeds etc.) as measured on development seeds.

**(superseded, kept for the record)** **SHIPPED 2026-12-03 21:04 UTC: Submission/submission.zip = v141** (sha a2128536..., copy /root/submission_review/submission_v141.zip,
source /root/swarm_dev/pkg/v141 built by mk_pkg from v141 = arm A (v140) + MULTI off by day). v100 backup: submission_v100.zip (4f01f53a...).
- Evidence at ship time (arm A, stratified, 282 night seeds: 108 v100-mistake + 105 clean + 69 empties): mistake seeds 132 -> 58,
  clean 0 -> 3, empties 0 FA; -46 +- 12 mistakes per 2000 seeds (z -3.8); x5 0.610 -> 0.733 (night theft 0.245 -> 0.131/seed,
  day unchanged 0.121). Thermal-frame reports 32/32 valid at 171 seeds, 5 repeats. Day regression 120/120 seeds identical to v100.
  Packaged agent without env switches == dev runs on 17/17 seeds. Timing equals v100 under identical conditions (0 strikes;
  the box was ~2x slower than on 12-02: v100 worst window 183-212 ms vs 98-107 ms then, so compare side by side, not to old numbers).
- ARM B (v139: look-ahead + dark-night scan) DROPPED at ~105 seeds/arm: -35 +- 28 vs A's -48 +- 27, A - B = -19 +- 29; B had MORE
  men with zero plain thermal frames (12 vs 7 missed), i.e. the extra thermal frames went to men already seen.
- Remaining after v141 (~101 mistakes per 2000: night ~53, day ~48); 0.8 needs <= ~74. A's missed night men (25 on 95 seeds):
  never in a frame / never detected 8, close-up failed (under threshold, deferred, partial, unsure) 10, taken for a reported man 5.
- Offline rejections tonight: thermal reports gated by the place rule instead of the reach gate (14 men gained vs 16 repeats
  risked on 581 logs); report at 2nd/3rd fence deferral (gains <= 4 men, costs 6 FAs); flatter thermal tilt needs COVIS
  threshold work (WATCH_NO_COVIS disables seen-apart above -30 deg) - sim (dbg/an1203/tilt_sim.py): missed men with an expected
  plain frame before hearing 26 -> 42 of 118 at -27 deg, untested in flight.
- Known small bug left: `prone_seen` on a reused track blocks a thermal report of a plainly upright walking man (seed 24247504);
  debug tool scratchpad/trep_dbg.py AGENT SEED MAX_DECISIONS T0 (prints the first blocking condition per thermal track).
- Tools added in dbg/an1203: cmp_strat.py, final_strat.py (natural-mix x5 from stratified runs), mk_final_dirs.py, plain_cmp.py,
  day_regress.py, timing_run4.sh (several agents in one pause), trep_place.py, tilt_sim.py, offcentre.py, gather_audit*.py.
  c40/run_queue5.sh = run_queue4.sh without the SP_* exports (for packaged agents).

**How to apply:** ship rule as in [[sentinel-standoff-plan]]; pick the arm by cmp_strat (arm minus arm on common seeds),
then build the day-gated copy of the winner, package with c40/mk_pkg.py + explicit --output, timing on idle pinned cores.
