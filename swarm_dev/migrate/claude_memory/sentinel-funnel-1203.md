---
name: sentinel-funnel-1203
description: 2026-12-03 per-man funnel analysis of v100 (why night loses men), thermal-frame + multi-report candidates v130-v136, dark vs moonlit nights, thermal blind zones, delta evaluation, tools collect130-132, dead ends
metadata:
  type: project
---

User (2026-12-03): "no progress - analyze the current algorithm, its advantages/disadvantages, find why it is not
improving, ship the best algorithm, score > 0.8". 0.8 needs ~0.09 mistakes/theft seed (v100 0.192; x5 ~ 0.978 - 2*m).

**Funnel loggers (dev only):** dbg/collect130.py (per-thief wide-frame rows, per-second timeline, close-up `labs` truth
boxes), collect131.py (+ `tdets` every thermal person box >= 0.6 judged as a report, `treps`), collect132.py (+ `errors`:
tracebacks the agent's act() swallows - USE THIS ONE). Funnel dirs c40/fn_v100 (529-seed list, 309 mistake seeds + 220
clean: weight clean x7.5 for natural mix), c40/fn_v119. Sim is deterministic (124/124 reruns identical).

**Root causes of night misses (night 0.247 vs day 0.121 mistakes/seed):**
1. Thermal blind strip: tilt -45 thermal swath +-6-11 m, lanes 25 m apart, thermal only half the frames, night colour net
   ~blind to men (113/115 in-frame sightings of never-detected men were colour frames). 63% of night missed men never got a
   close-up. "Heard first" is mostly a proxy for this geometry. v119's -33 thermal frames remove this group...
2. ...but then the night 7x close-up net fails: plainly visible men (35x105 px at 43 m, stooped/cutting) score 0-0.5.
3. "Dead" rule (close-up reads animal >= 0.6 -> track dropped for good): kills 20 real men per 395 fires at night, 0 by day.
4. Half-hidden ("partial") veto at night: 9/10 fires would have been valid reports.
5. Runners inside 2-10 s only: unreachable.
6. Identity: tight crews shown in ONE close-up are held as the reported mate by position; ~40% of wrong holds sit
   behind an earlier bad report.

**Evidence for thermal-frame reports:** thermal person boxes >= 0.85 on thieves: 1893 valid vs 10 bad boxes (fn_v100),
1165 vs 8 (fn_v119); rendered far frames with 265 dogs/482 trucks: 0 false >= 0.75. Reports on a feed frame need
REPORT_IMAGE=0.0 and the frame <= 24 m above ground; several reports per frame are allowed by reports.py.

**Candidates (all copies of v119 = v100 + night tilt -33 thermal/-45 colour + far_defer + models/thermal_h):**
- v130: + night thermal-frame reports (plain >= 0.85, >= 2 hits, surely new by reach/co-visibility), keep rule (a "dog"
  close-up does not kill a plain thermal person until 3 of them), re-zoom plain tracks every 20 decisions.
- v131: + no partial veto at night (SP_PARTIAL_N=0), "no look, elsewhere" for thermal-reported men (R0 12 m + 0.25 m/s).
- v132: + MULTI (day and night): report the other person boxes of a report/hold/gather close-up when no ledger man
  could stand there or each is plainly matched to another box; image veto on 'look' holds.

**Dead ends (offline, do not retry):** position-only "elsewhere" veto on holds (132 weighted repeats vs 8 finds by day);
reporting "unsure" tracks (36 repeats vs 8 finds); v129 (v100 + thermal_p + ncol_q) REJECTED: 173 vs 172 on 704 night seeds.

**Later the same day (v133/v134, evaluation started 16:37 UTC, results not read when this was written):**
- v133 = v132 + no report before decision 125 (all 5 reports before 12 s in 2188 seeds were dogs leaving the dock) + night
  "odd size" rule (close-up box longer side < 0.33x or > 1.3x a standing man at that range -> no report, half-hidden try).
- v134 = v133 + MULTI by the standard same-man test (`_side_who`: side box is new if no ledger man within reach has
  p_same >= 0.35 / a close look). The strict MULTI rule of v132 never fired (always "unsure").
- Queues c40/queue_x133n.txt (1249 night seeds -> c40/a133n, f5_v133n, f6_v133n, f5e_v133n, f6e_v133n) and
  c40/queue_x134d.txt (207 day seeds whose v100 log has a confirmed close-up with 2+ men -> c40/a134d, f5_v134d).
- Delta evaluation: the sim is deterministic, so a rule only changes seeds where its code path fires (checked: v132 with
  SP_MULTI=0 by day == v100 on 3 seeds). Day changes only need the candidate seeds; the rest equals v100.
- Scratchpad tools are lost on reboot: cmp132.py (paired by night/day x lone/crew/empty), attr133.py (verdicts by report
  path, repeats by rule, men gained/lost). Report paths come from collect132's `rep_paths`.

**Measured this session (v100, 1967 natural-mix theft seeds):** missed day 77 / night 204, FA 96 (repeat 56, no_object 30).
- Night miss rate by reaction: work_on 8.0%, freeze 8.2%, hide 8.1%, run-once-seen 18.8%, bolt-on-hearing 75% (bolters
  are ~4-6% of men). Day non-reacting men ~2.5%.
- Night 7x close-up net confirms 82-91% of well-aimed close-ups (day 92-100%): upright 93/92/82/56% at <25/25-40/40-60/60+ m,
  low poses 88/78/66/27%. Failures repeat per man (same man read "dog 0.3-0.5" 4-6 times), so retries do not help.
- Identity: 10022 decisions; right holds dominate every (distance, time, p_same) cell: no threshold or position rule pays.
  Wrong holds cost 49 men by day and 43 by night; the seen-apart rule is right 300 times vs 9 wrong.
- Fence-entry watch is NOT a lever (men heard at entry missed 24% vs 19%); sim rules: hearing 20-40 m x wind x 1.2 at
  night, men listen only once inside, reactions work_on 0.2 / freeze 0.4 / hide 0.25 / run 0.15, half of runners bolt unseen.
- Other person boxes >= 0.6 in confirmed close-ups were thieves with good boxes 53/53 by day, 25/25 at night; ceiling
  17 + 17 missed men.

**v135 (17:40 UTC) = v134 + fixes for men reported with no look on file (thermal-frame or far reports):**
- First v133 results (80 night seeds: 11 mistakes vs v100 15; thermal reports 15/15 valid) showed 2 repeats from one bug:
  REOPEN/PAIR drops the man from BOTH tracks seen apart, and with no look neither can win him back -> the reported man is
  reported again. v135: his own (reporter) track keeps him (SP_NOLOOK_OWN).
- "no look" holds by place: P(same man | distance, time) from 10022 judged v100 decisions -> hold only within
  min(5 m + 1.2 m/s * dt, 35 m) (SP_NOLOOK_NEAR/NEARV/FAR); place veto when another box of the close-up stands where
  he was just seen (SP_NOLOOK_SIDE).
- FAR_NOW (SP_FAR_NOW): night close-ups beyond 55 m used to be deferred ("far_defer"); in fn_v119 deferrals decided
  "first"/"out of reach" lost 9 men for 3 bad reports saved -> v135 reports those at once and keeps no look (far looks
  are poor references). Untested risk: more no-look men -> place-only identity. Delta test: SP_FAR_NOW=0 on seeds whose
  v135 log has `far_now` reads.
- Queue c40/queue_x135n.txt -> c40/a135n, f5_v135n, f6_v135n, f5e_v135n, f6e_v135n (all 1249 night seeds; v133 stopped at
  ~170). v135 day == v134 day by construction (all three changes need a man without a look).
- v134 day interim (46 of 207 candidate seeds): 5 vs 7 mistakes; 23/23 extra (side-box) reports valid, 1 repeat of a man
  first reported as a side box.
- Low ceilings measured (do not build): group reports from one frame (6/32 day, 8/91 night missed men stood within
  10 m of a mate at his report); look-back at the held man's last place (~5% of mistakes); 3x lens by day works with
  the zoom net (6 seeds, same score) but has the same low ceiling.

**Evening results and v136 (18:30 UTC):**
- v133 night FINAL (runner stopped at 156 theft + 23 empties): 24 mistakes vs v100 33 (-9 +- 6.1; missed 16 vs 27, FA 8 vs 6;
  thermal reports 25/25 valid; empties 0 FA). v134 day at 126/207 candidate seeds: 20 vs 20 (extra side-box reports 45/45
  valid but every such man was also got by v100 later) -> MULTI by day is harmless and gains nothing measurable.
- Night success is set by plain thermal frames per man (>= 0.85, IoU .5; fn_v119 260 logs): 0 frames 53 missed / 6 got,
  1: 13/6, 2-3: 21/16, 4-7: 17/59, 8+: 14/395. 45% of v119's missed men were never plain in thermal.
- Thermal brush = 16-48 m ahead, +-7.4 m wide near, +-17 m far (tilt -33, 17 m up); lanes are only 41-69 m long and
  25 m apart -> the first ~16 m of every lane and the middle of the strips between lanes never get a thermal frame.
  Of 53 never-plain missed men: 14 had the drone within 15 m, 14 at 15-30 m (never in the forward cone), 13 never within
  30 m, 12 in the cone but not plain.
- NIGHTS ARE BRIGHT OR DARK (moon lux per seed, camera.moon_lux): colour frame mean brightness 0.06-0.13 on dark nights
  (pure grain, men invisible; night colour net finds 0-5% of men), 0.18-0.41 on moonlit ones (80-100%). ~30% of night
  seeds are dark and miss about twice as many men. Night vision (IR beam) works at 7x zoom only, so nothing helps the wide
  colour frame there. Per-seed ncol share histogram of 385 seeds: 0-5% 68, 5-20% 52, 20-40% 39, 40-60% 36, 60-80% 67, 80-100% 123.
- Geometry sims on logged paths (scratchpad -> dbg/an1203: thermal_sim.py, turn_sim.py, ahead_sim.py, blind_zone.py,
  plain_count.py): heading swing +-15 deg = no gain; facing the point 28 m further ALONG THE ROUTE: missed men with >= 4
  in-cone frames 45 -> 62 of 118, got men with <= 1 frame 34 -> 29 (no harm). Looking into the lane only from the
  connector does NOT help; the gain comes from the last 28 m of each lane looking round the corner.
- v136 = v135 + SP_LOOK_AHEAD 28 (night: face the route point 28 m ahead) + dark-night feed pattern C,T,T,T
  (SP_DARK_RUN 3, SP_DARK_LEVEL 0.155 on the median of 6 colour frame means) + SP_TREP_NOW (plain thermal man whose
  close-up failed once is reported though another close-up is on its way; that close-up becomes his first look).
  Day unchanged. Frame tool: scratchpad dump_wide.py AGENT SEED T0 T1 OUT_DIR.

**How to apply:** ship rule unchanged ([[sentinel-standoff-plan]]): paired total vs v100 clearly negative (~2 sigma) and
the untouched part not positive; then night-empties FA check, timing on idle pinned cores, mk_pkg with explicit --output.
Related: [[sentinel-failure-analysis-1203]], [[sentinel-prone-renders]], [[sentinel-wind-route]].
