---
name: sentinel-day-rebuild-1209
description: 2026-12-09 day part work (user target day < 20 per 2000) - day mistake profile by cause, late single pass v250, box-confidence gate v251, stand-off probe by day (zoom net good to 100 m, thermal night net fails), tools and data
metadata:
  type: project
---

User asked 2026-12-09 ~16:05 UTC: "update day's part ... about 55 mistakes on day per 2000 ... reduce it to less than 20. First run
deep research and then update day's part." Research report: /workspace/swarm_dev/reports/Daytime patrol mistake reduction.md
(notes in research_notes/ of the same name). See [[sentinel-scope-night-only]] for the scope change.

**Day profile of the current day controller (v100 day = v233/v246 day), 865 unselected day theft seeds (c40/a100 + f5_v100),
re-weighted to the crew mix: 49.1 mistakes per 2000 (36.2 missed + 12.8 FA).** Per seed by crew 1..5: 0.042 / 0.147 / 0.211 /
0.279 / 0.545; missed per MAN is flat (3.9-5.2 %), so it is not only a crew problem. Causes (weighted per 2000): held as a
reported man 17.8, never close-up'd 6.0, half-hidden veto 2.7, close-up never sure 2.8, sure only outside the fence 2.8, put off
2.3, other 1.8; FA: no_object 6.2, repeat 5.3, not_threat 0.9, wrong_class 0.5.
- The 37 held-missed men: 16 taken for a validly reported mate, 12 "unsure" never resolved (p_same 0.35-0.83), 9 held as the
  ledger man made by a BAD-BOX report (own or mate's) -> bad boxes cost 13 FA + 9 men = 21 % of day mistakes.
- Bad boxes (14 of 1541 day reports): the close-up net's own score predicts them: p >= 0.85 -> 0 bad of 1026; gate
  "p < 0.8 and refiner rating q < 0.82" holds 13 of 14 bad boxes and 17 % of reports (q = refiner's rating of the raw box).
- Scratch tools (may be lost): scratchpad dayprof.py, dayfunnel.py, boxq.py, holds.py.

**Sim facts found 12-09:**
- Day/night is known at the FIRST observation while docked: ground_distance reads 0.5 m by day (downward cameras' minimum) and
  0.1 m at night (IR sensor), ground_distance.py DAY_RANGE (0.5, 16) / NIGHT_RANGE (0.1, 8). Checked on 3 + 3 seeds.
- theft.inside(ep, n, step) uses min(step, ep.step): in docked generators (ep.step = 0) it answers for t = 0. Use
  ep.theft.site.holds(x, y) with actor.at(t) instead (the labels' inside flag from generators is NOT reliable).
- Nobody leaves before 300 s unless alarmed (CARRY_AFTER_S 300-560, and only once the camera has seen him inside); everyone
  is in by 236 s: 236-300 s is a window with every thief inside.

**Candidates (day only; night untouched):**
- v250 = v246 + n200/mk34.py: by day docked for the first 120 s, then ONE sweep far end first (v170's switches made day-only).
  Earlier evidence: v170 / v171 on 150 day dev seeds 25 -> 18 mistakes (FA 9 -> 2), z -1.0, never confirmed. Smoke 3/3 ok
  (take-off 127 s, landed 349-360 s). Dev test: c40/jobs_dd1_all.txt -> c40/dd1_v250 (865 seeds of c40/dev_day1209.json whose
  `base` holds the logged v100 results; 40-seed equality check of v246 in c40/dd1_v246).
- v251 = v250 + n200/mk35.py: box-confidence gate (report waits for another close-up when p < 0.8 and q < 0.82, up to 2 more
  looks 2 s apart; not for runners / watched tracks / while homing). Built, not flown yet. Delta evaluation: only seeds whose
  v250 log has such a report change.
- dbg/collect202.py now also dumps the day patrol's close-up log as `reads` (no truth labels).

**Stand-off by day (probe data/dstand_probe, 44 seeds, dbg/an1209d/gen_daystand.py + eval_daystand.py):** from 40-100 m, eye 18 m
up, drone docked (nobody reacts): man in sight 94 / 90 / 86 / 85 % at 40-55 / 55-70 / 70-85 / 85-100 m. EXISTING 7x zoom net
gives a good box (IoU .5, score >= .5) 90 / 83 / 81 / 73 % (man 91 / 72 / 57 / 45 px) = nearly every man in sight. Colour main
frame (day net): found 82 / 62 / 30 / 14 % (14 / 11 / 9 / 7 px). 3x zoom: 84 / 71 / 49 / 26 %. Thermal with the night net: ~20 %
(by day men are darker than the ground 56 %, brighter 38 %, median contrast only -8..-21 of 255). So a day stand-off design
needs a FINDER (far colour or day thermal net); confirmation by 7x zoom already works. Finder training frames: data/gendf
(500 seeds) + data/gendf_val (60), dbg/an1209d/gen_dayfar.py (thermal + colour from the same eyes, 25-115 m).

## 2026-12-09 evening: identity findings on the 865 logged day flights (v100 day), tools in dbg/an1209d/
- Crews make 85 % of day mistakes (per 2000: lone 7.5, crew2 20.6, crew3 11.0, crew4 5.6, crew5 4.4). `day_funnel.py DIR.. --crew`.
- **Bystander lead (v253, n200/mk37.py):** of 62 missed crew men, 32 (15.2 per 2000) stood WHOLE in a mate's 7x close-up
  and were never boxed there (724 of 8195 thief close-ups hold >= 2 whole thieves). Wide track ids swap between mates all
  the time, so the single picture is the only reliable "different men" proof. v253 = v250 + (a) a man in the picture with a
  plainly nearer look at a reported man keeps him, (b) a whole bystander scored >= 0.85 with no reported man left to be is
  reported on the same picture (report queue; zooms blocked until it is empty). Flags SP_BYSTAND, SP_BY_REPORT.
- Same-man rule refit (`refit_same.py`): shipped weights 133 wrong holds + 13 wrong news per 1535 look decisions; any refit
  just trades one for the other (57 + 85): the rule is information-limited. A wrong hold costs ~0.2 mistakes, a wrong new ~1.
- Reach cannot separate: re-sighted reported men truly moved median 21-45 m (arrival walks, moving on).
- Look-back ("alibi") idea: first v250 data = 2 of 4 wrong far holds had the reported man still at his place, but 3 of 42
  right holds had another man there (false alibi) -> not worth building unless more data changes it (`far_holds.py`).
- Bad boxes are mostly half-hidden men (box on the upper body, visible legs below a panel): 10 of 13.
- Baseline logs c40/a100 + c40/f5_v100 have truth-labelled `reads` but NO `timeline`; flights since 12-09 17:09 have both.
- v246 re-flown on 40 dd1 seeds = logged baseline exactly (determinism holds).

## 2026-12-09 19:00-19:45 UTC: late pass profile, look back (v255), tilt (v256/v257), queue q3
- **v250 (late single pass) on ~555 paired dev seeds = level with the day baseline** (55.1 per 2000 vs ~57 on the same
  seeds). Profile per 2000 (491 seeds): never close-up'd 15.4 (baseline 6.0), held as a reported man 12.0 (17.8), unsure never
  settled 5.7, FA no_object 6.2, FA repeat 6.2, rest ~9. Per crew 1..5: 12.1 / 13.2 / 11.9 / 6.4 / 11.4 (lone thieves lose
  more than in the baseline: 7.5). The 20 never-seen men: ~3 run on hearing the TAKE-OFF at 120 s (inside near the dock),
  ~9 came in after the sweep had passed their end, ~8 stood near the path but stooped under a table edge / lay flat.
- **v253 bystander trial stopped at 42 of 80 flights: identical to v250 on every paired seed** (bystander reports almost
  never fire: the unreported bystanders stand outside / at the fence).
- **The day sweep camera tilt is -45 (TILT_DEG), so the frame shows only 5-54 m ahead** (-32 shows 10-216 m). I had
  believed -30. v257 = v250 + day tilt -32 (two lines of n200/mk36.py); smoke 4 seeds: coverage 1.0, more close-ups.
- Sim text (theft.py docstring): a worker "stoops under [the table's] edge" to cut; "a picture alone never sets him off: a
  zoom from further than he can hear finds him at work"; reactions come from HEARING only; all enter by the first hole.
- Coverage rule (coverage.py): a 2 m cell counts when in the shown frame from <= 20 m up with a pixel spanning <= 0.083 m
  of ground there (slant-stretched) -> only cells within ~19-21 m over the ground: the 25 m lane sweep cannot be widened
  (one pass ~170 s without stops; patrol 390 s; the baseline flies out and back = two passes).
- Reports already happen far: 388 of 827 v250 reports were made from 50-200 m over the ground, 98-99 % valid at every range.
- **Look back (v255 = v254 + n200/mk39.py):** before a far "same man" call by the look rule (or "unsure"), with the rule's
  p < 0.95, the man's last place >= 16 m from the new sighting and 12-95 m from the drone, the drone stops, turns nose and
  camera to that place and takes one 7x close-up (1-2 s). A man there who is plainly him (trusted look < 0.3, or < 0.6 and
  0.3 nearer than the new man's, or within 2.5 m of the place and no less like him than the new man) = alibi: the new
  man is decided again without him (track `alibi_not`, man `alibi` reach test, `lb_go` re-zoom). Else the first call stands.
  Evidence on v250 logs: far look/unsure calls with p < 0.95 are right only ~half the time (v250 34 right / 35 wrong,
  baseline 83 / 45), ~0.14 such calls per flight; of 13 men lost to a wrong same-man call 8 had the reported man still
  within 6 m of his last place. A position-only alibi is NOT safe (2 of 13 right calls had another man within 2.5 m).
  Smokes clean; first correct alibi recovered a missed man (seed 21274784...). Tool `dbg/an1209d/lb_stats.py DIR.. [-v]`.
- Repeats in v250 (7): 3-4 come from tight crews at the hole (tracks swap, the "seen apart" contest drops the label of the
  true man), 1 from GATE_CLOSE_D = 0 (a look at 0.095 gated out by reach). Bad boxes (11): the gate p < 0.8 and q < 0.82
  would hold 10.
- **v256 = v255 + day tilt -32 = the combined arm.** Queue q3 (c40/build_q3.py, started 19:42 UTC): v256 on the 865 dev
  seeds -> c40/dd1_v256 (read at n = 300 and n = 600 vs c40/dd1_v250), v255 on 150 crew seeds -> c40/dd1_v255, v251 on
  the 189 gate seeds -> c40/qg_v251. Dev tests of ~200 crew seeds cannot separate effects under ~15 per 2000: judge the
  rules by their truth-labelled log entries, the whole by the paired total.
- **Tool c40/sched.py JOBS TOTAL**: runs a jobs file while keeping ALL flights on the machine <= TOTAL (cap editable in
  JOBS.cap); use it instead of run_c202m.sh when queues overlap. Memory at 88 flights + frame generation: 309 of 342 GB.
- Expected score told to the user 19:10 UTC: zip v233 ~0.73 (night ~47 + day ~54); day update, if day reaches ~35: ~0.77.

## 2026-12-10 01:20 UTC: queue q3 results (all 865 dev seeds; per 2000, crew-weighted)
- **v250 (late single pass) = baseline: 50.3 vs 49.1 (+1.2 +- 7.4).** No reason to change the day schedule.
- **v256 (v255 rules + day tilt -32) REJECTED: 57.9 vs v250 50.3 (+7.6 +- 6.4).** Missed 38.0 -> 31.9 (never close-up'd
  8.7 -> 5.5, unsure 5.6 -> 1.3) but FA 12.3 -> 26.0 (repeat 4.6 -> 12.3, no_object 7.3 -> 11.9; lone seeds FA 2 -> 12).
  Same lesson as v62 (11-25): far-looking sweep -> far first reports -> the man's later near look does not match -> repeats.
  On the 150 crew seeds v256 56.5 vs v255 41.5: the tilt is the harmful part.
- **v255 (bystander mk37 + mk38 + look back mk39, no tilt) on 150 crew seeds vs v250: -7.5 +- 6.2 (z -1.21)** (cmp_day's
  per-2000 on a crew-only set is already in all-seed units, crew part only). Look backs (v256, 94 in 865 flights, 1.1 s each):
  70 'truly M' cases -> 0 false alibis; 19 'not M' cases -> 7 alibis (4 then reported valid). Bystander reports 87 valid, 3
  repeat, 2 not_threat.
- **Box gate v251 on the 223 gate seeds vs v250: FA 16 -> 4, missed 20 -> 23 (-12.9 +- 15.4 on those seeds = about -3 per
  2000 overall).** Of 275 held reports: 20 bad boxes stopped, 241 valid reported later, 14 valid LOST (5 no later close-up,
  9 later close-ups never reported). A tighter q cut does not work (baseline bad boxes have q up to 0.815).
- Wrong same-man calls are flat over range (5-8 % of holds at every distance): range is not the lever. 'close look' wrong
  holds of a mate (47 in v250): 26 had the mate's earlier look already filed under M (snowball), 20 a clean gallery (tight
  pairs 0.4-2 m apart, look-alikes). mk38's gallery door halves them (v256: 22).
- cmp_day `per 2000` on a subset = per-seed means of the subset x crew weights (missing crews contribute 0).
- Finder training done 21:34: models/cfar_a (colour far finder) recall on far frames 0.667 -> 0.791, fp 297 -> 524 per
  2525 frames; models/dtherm_a (day thermal) recall 0.65. Not used: seeing farther hurts identity (see v256).
- **v260 = v246 day schedule (two passes) + mk37 + mk38 + mk39 + mk35 gate, tilt -45** = the day candidate (built 01:22).
  v259 (v250 with two-pass defaults) == v246 on 4 seeds, so on the two-pass schedule flights stay identical to the baseline
  until a rule fires (low paired noise). Dev queue c40/jobs_q4.txt -> c40/dd1_v260, read with c40/read_q4.py N.
  Tools: dbg/an1209d/rep_range.py, hold_range.py, close_wrong.py.

## 2026-12-10 03:00 UTC: v260 early dev read, candidate named, confirmation stage 1 flying
- v260 dev read at n=400 (c40/read_q4_400.txt): 48.4 -> 37.4 per 2000, -11.0 +- 6.0 (z -1.85); 715 valid / 1 no_object /
  5 repeat; all landed, coverage 1.0, 0 errors. `candidate: v260` written to c40/confirm_day1209.json BEFORE its flights.
- Queue q5 (c40/jobs_q5.txt, c40/sched.py cap 84, replaced q4b whose scheduler alone was stopped): stage-1 base arm rest
  (v246 -> c40/cd1_v246) + candidate arm (v260 -> c40/cd1_v260) + 100 empties (c40/cde_v260) + 20 night seeds both
  (c40/cdn_v246, c40/cdn_v260), then the dev remainder of v260 (c40/dd1_v260, final read `c40/read_q4.py 865`).
- Reader: `python3 c40/read_cd.py 1` (stage 1) / `12` (pooled); refuses until complete; prints cmp, funnels, side conditions.
  Stage 2 dirs would be c40/cd2_v246, c40/cd2_v260 (flown only if stage 1 has -2.18 < z < 0).
- v260 leftover day mistakes (409 dev flights, 38 mistakes; tool dbg/an1209d/miss_cases.py DIR --cause X):
  held as reported man 8 (7 tight pairs < 4 m, 'close look' d < 0.25: look-alike mates / second body never boxed);
  sure only outside the fence 7 (ALL: man cutting the fence as the drone flies by, steps in with the drone 5-15 m away,
  hears at once, inside only ~5 s; near-overhead looks score 0.38-0.46, far looks 30-45 m score 0.85-0.97);
  never sure 5 (ONE look p 0.40-0.57 with good box, no second look); repeats 5 (3 look rule d 0.8-1.4 right after the
  report, 2 runner out-of-reach); never close-up'd 4 (3 lone runners heard at 30-35 m, drone never within 25 m);
  box gate never settled 3 (2 would have been valid); half hidden 2; unsure 2; put off 1; no_object 1.
- ROOT CAUSE of "no second look" (13 of 38): a close-up is only asked for a figure the wide finder boxes in the current
  frame (zoom_req set in the `placed` loop of _look); a stooping/frozen/hiding man is not boxed again.
- v261 = v260 + FOLLOW-UP LOOK (n200/mk40.py, SP_FOLLOWUP): open track (person p >= 0.35 not settled, gate hold, partial,
  unsure, alibi) is zoomed again at its last place without a wide box (2.5 s later if nearer, else 5 s; <= 3 per track,
  12 per patrol, within 40 m, 45 s). Fires in ~60 % of flights (252 of 410 have an open look) -> screen on all dev seeds
  and on empties (risk: decoys scoring 0.35-0.6 get more looks). Smoke c40/smoke_v261 (13 open-miss seeds + 6 controls).
- v262 = v260 + short day fence watch (existing WATCH code: SP_WATCH 1, SP_WNIGHT 0, SP_WCREW 1, SP_WS 18, SP_WTOTAL 45).
  Trigger = a deferral: 132 of 409 dev flights (17 of the 38 mistakes are in them). History: watch never reliable
  (11-26/27/30); smoke c40/smoke_v262 (7 fence-runner seeds + 9 trigger controls).
- Memory: day sims ~2.1-2.5 GB each; 117 at once = cgroup RSS 235 GB (limit 342, cache reclaimable). cgroup v1 files:
  /sys/fs/cgroup/memory/memory.usage_in_bytes, memory.stat (total_rss), memory.failcnt.

## 2026-12-10 04:25 UTC: add-on screens on v260 (v261-v264)
- v261 passive follow-up: smoke 13 -> 13 (place rarely in the sweep frame, 5-54 m ahead). v263 = v261 + ACTIVE
  follow-up (n200/mk41.py: stop, turn nose + gimbal on the place via the look-back manoeuvre, zoom; <= 3 a patrol):
  smoke on the 13 open-miss seeds + 5 controls: 13 -> 8 (biased set; the zoom at the stale place itself shows nothing,
  the gain comes from the turn bringing the man back into the wide picture). It changes ~all flights (450 of 453 have
  an open look) -> unbiased screen needs all dev seeds (paired SE ~5 per 2000 on 450): NOT yet flown (c40/jobs_s263.txt
  prepared: 432 flights + 15 controls -> c40/s263, c40/s263ctl).
- v262 short fence watch, UNBIASED dev screen (c40/read_s262.txt; reader c40/read_s26x.py CAND_DIR TRIG_LIST UNIVERSE):
  453 dev seeds, 146 trigger flights (= v260 flight has a deferral; other flights are bit-identical to v260):
  34.6 -> 35.2 per 2000 (+0.6 +- 6.0). Fence misses 7 -> 2, BUT 5 not_threat reports (mates still outside the hole
  placed inside from 31-48 m; one gross 8.5 m error right after the watch ended) and each such man then held as
  himself: +10 mistakes. Placement error by range (p >= 0.6 looks): < 20 m 2 % over 2 m; 30-40 m 10-15 %; 40-50 m 20 %.
- v264 = v262 + FAR EDGE rule (n200/mk42.py; only within 90 s / 20 m of a watch, so non-watch flights stay identical
  to v260): depth inside needed = 1 m + 0.15 m per metre of range over 20 m; from 28 m a man placed < 10 m inside needs
  an earlier look (0.8-8 s) that placed him inside; no far bystander at the fence line. Screen on the same 146
  trigger flights -> c40/s264, read-out c40/read_s264.txt (rule was fitted on these seeds: optimistic).
- Plan if v264 screens well: pre-register (BEFORE stage 1 is read) v264 vs v260 paired on the stage-1 seeds, flying
  v264 only where the v260 stage-1 flight has a deferral (c40/cd1_v260 reads, `deferred` flag).
- Session restart at ~04:18 UTC killed the waiters; re-armed: stage 1 (read_cd.py 1 -> c40/read_cd1.txt), s264.

## 2026-12-10 05:15 UTC: user asked again for related data + papers, then cut day mistakes
- Research round 5 "Daytime patrol leftover mistake fixes" (5 researchers launched 05:18 UTC; notes in
  /root/swarm_dev/research_notes/Daytime patrol leftover mistake fixes/, report to
  /root/swarm_dev/reports/Daytime patrol leftover mistake fixes.md, builds on "Daytime patrol mistake reduction").
  Topics = the leftover causes found today: lost-figure reacquisition, drone noise / stand-off, geolocation error +
  image-space fence test, look-alike tight pairs, far small-person detection + motion cue.
- First v264 screen was VOID (mk42 bug: `_fe_on` unpacked a 3-element watch_log entry; act() swallows exceptions, so no
  close-up was read after a watch). Fixed; v264 rebuilt; agent now counts swallowed exceptions (act_errors, exported
  by dbg/collect202.py). LESSON: after any agent patch check act_errors / by_error in the smoke logs before screening.
- Told the user 04:58 UTC: zip v233 = night ~43-47 + day ~49-54 per 2000 -> score ~0.73; v260 day ~37 (dev) -> ~0.76-0.77.

## 2026-12-10 05:56 UTC: who is still missed by day (v260, 453 dev flights) and why far-first is not the fix
- By reaction type (log `hear[m].first_hear.reaction`): run 124 men / 22 missed (18 %), hide 208 / 5, freeze 306 / 4,
  work_on 164 / 2, never heard 25 / 0. 73 % of valid reports are already made BEFORE the man hears.
- Runners who heard before any picture showed them inside (`seen_before` False): 26 men, 16 missed (13 of the 26 hear on
  stepping through the hole = fence cases, 9 missed; 13 worked 30-170 s first, 7 missed). Runners seen first: 98, 6 missed.
- By crew (per 2000): lone 8.9 (10 misses, 0 FA: 4 fence runners, 3 field runners, 3 poorly visible men with ONE look
  p 0.40-0.67), crew2 12.8, crew3 7.2, crew4 4.5, crew5 1.1. First heard in pass 1: 435 men / 14 missed; pass 2: 392 / 19.
- Sim limits (contract.py, reports.py): reports valid only from <= 24 m over the ground (MAX_REPORT_HEIGHT_M), drone cannot
  rise more than 45 m over the dock (HEIGHT_LIMIT_M), day sweep flies at 17 m (CRUISE_HEIGHT_M), gimbal has tilt only (no
  yaw), lenses 3x (35 deg diagonal) and 7x (15 deg), 80 zooms. Hearing is 3-D: vertical offset at first hearing 10-18 m.
  theft.py: HEAR_M 20-40 x wind (1.25 still / 1.0 / 0.65 strong) x (1 +- 0.25 down/upwind), cap 60; reactions work_on .2,
  freeze .4, hide .25, run .15; half the unseen runners bolt at once, the others lie flat until a picture shows them.
- Return pass 7 m higher (24 m): 107 of 392 pass-2 hearers would never hear, but only 2 of the 19 pass-2 misses (the
  missed men have long reach, 36-48 m); "cruise 20 m" was already worse in November. NOT worth flying.
- Far-looking tilt does NOT save runners: on 382 paired lone seeds v250 13 missed / 2 FA vs v256 (tilt -32) 11 missed /
  12 FA (6 no_object, 4 repeat, 2 wrong_class). Lone-thief misses are ~4-5 % of lone men under every schedule tried.
- Scratch tools (session scratchpad, may be lost): pop.py (population by reaction), unseen.py, p2h.py (height what-if).
- Conclusion: no cheap big lever. A real cut below ~28 per 2000 needs a new patrol (find men from beyond earshot with a
  finder that sees 60-100 m: day thermal / 3x tiles, confirm by 7x, report from <= 24 m at stand-off, low coverage sweep
  last) = a rebuild of the size of the night one; the night stand-off itself sits at ~45 per 2000.
- **Scheduler trap (found 06:00 UTC 12-10):** c40/sched.py with a higher TOTAL does not take "the 12 extra slots": it takes
  EVERY slot the main queue frees until its own jobs run out (the main one only starts below its lower cap). The v264
  screen starved stage 1 for ~25 min. Use `c40/sched2.py JOBS TOTAL OWN` for side queues (OWN = most flights of its own;
  editable in JOBS.own). v263 dev screen queued with it (c40/chain_s263.sh, 96 total / 12 own) behind the v264 screen.
- Research round 5 report delivered 05:58 UTC: /root/swarm_dev/reports/Daytime patrol leftover mistake fixes.md (ranked: ghost
  second look, position-first identity + head count + wider pair picture, fence-referenced placement, stand-off watch,
  motion nominator on the far strip; data KIOS + TrackID3x3 CC BY 4.0). Held men (8 in 453 v260 dev flights) by truth
  geometry: 4 in a tight group 1-6 m from the man they were taken for (pair/group picture could prove two bodies), 3 taken
  for a man 30-130 m away or gone ('close look' d < 0.25: his file holds the mate's looks from the hole), 1 behind a bad box.

## 2026-12-10 06:10 UTC: v264 screen = level; far-edge rule refit -> v266 / v267
- **v264 (fence watch + far edge rule) on the 146 trigger flights (c40/read_s264.txt): 34.6 -> 34.1 per 2000 (-0.5 +- 5.5).**
  No errors, no not_threat. "Sure only outside the fence" 7 -> 1 (the watch works) BUT "put off and not taken up" 1 -> 6:
  the depth slope (1 m + 0.15 m per metre over 20 m) blocked men walking 1-3 m inside along the fence, looked at 18 times.
- Depth-inside estimates logged by v264 (`in_by`, `far_m` in reads; 2052 looks): placement error median 0.4-0.5 m at EVERY
  range up to 70 m; gross errors (> 2 m) 0 % under 20 m, 3 % at 20-28 m, 6-7 % at 28-44 m, 11 % beyond: rare outliers, not
  a growing spread. From >= 28 m (1303 looks truly inside / 399 truly outside): depth >= 1 m passes 93 % / 16 outside looks;
  the slope rule 16 % / 2; "this look and the previous one (0.8-8 s before) both >= 1 m" 70 % / 1. So the two-look rule is
  the right far-edge rule; the slope was wrong.
- **v266 = v264 with FE_K 0 (two-look rule + no far bystander at the fence line only).** Screen on the same 146 trigger
  flights -> c40/s266, read-out c40/read_s266.txt. **v267 = v266 + follow-up looks (mk40 + mk41)** = the bundle candidate
  (v265 = same on v264, smoke c40/smoke_v265 only for the error check).
- Queue caps (sched.py counts ALL flights): to keep the main queue at 84 beside side queues, set main JOBS.cap = 84 + sum of
  side OWN caps, and give the side queues (sched2.py) a higher TOTAL (e.g. 140). 120 flights at once = 249 GB RSS, fine.
- 07:22 UTC: v265 smoke (32 biased seeds, c40/smoke_v265): v260 22 mistakes -> v265 12; 0 act_errors, all landed (latest
  381 s), coverage 1.0: the bundle runs clean. **Throughput lesson: 120 flights at once gave only ~200 flights/h (load
  average ~400) against ~300/h at 84: do not oversubscribe the 92-core quota; keep the machine total at <= 88.**

## 2026-12-10 09:10 UTC: v266 screen + pre-registered add-on test
- **v266 (v260 + fence watch + far-edge two-look rule, no depth slope) on the 146 trigger flights (c40/read_s266.txt):
  34.6 -> 29.1 per 2000, -5.5 +- 4.1 (z -1.34)**; trigger flights 18 -> 11 mistakes (missed 15 -> 10, FA 3 -> 1); fence
  misses 7 -> 1, put off 1 -> 3; 0 act_errors, all landed, coverage 1.0. fe_wait fired 122 times (117 on men truly inside:
  the two-look rule mostly just delays). Rule chosen on these dev seeds -> optimistic.
- **Pre-registered 09:10 UTC (before stage 1 of v260 is read): c40/confirm_addon266.json** = v266 vs v260 on the stage-1
  seeds, v266 flown only on trigger seeds (v260 stage-1 flight has a `deferred` read), 10 non-trigger controls, empties
  triggers, 20 night seeds; ship rule z <= -2.18 at stage 1 or pooled with stage 2 (stage-2 seeds need v260 flights first),
  STOP if z >= 0; ships only if v260 itself passed. Tools: c40/build_addon266.py STAGE (jobs + trigger lists),
  c40/read_addon.py 1|12, c40/chain_addon266.sh (armed: waits for every stage-1 flight, then q5 cap 16 and the add-on
  queue at 88). Dirs c40/ca1_v266, cae_v266, can_v266, cactl_v266.
- v267 = v266 + follow-up looks (mk40 + mk41), built, not flown; v263 screen paused at 44 of 432 (c40/jobs_s263.txt.own 0).
- **10:00 UTC 12-10: v260 confirmation STAGE 1 (c40/read_cd1.txt): 40.0 -> 33.1 per 2000, -6.9 +- 4.9 (z -1.40)** ->
  -2.18 < z < 0 -> stage 2 flown per the rule (c40/jobs_cd2.txt, 1000 flights, c40/cd2_v246 + c40/cd2_v260, sched2;
  pooled read `c40/read_cd.py 12` -> c40/read_cd12.txt). Side conditions pass: empties 0 FA, all landed, night 20/20
  identical, coverage 1.0, act p99 worst 323 ms (loaded). Stage-1 profile: held 11.2 -> 7.2, no_object 4.3 -> 0.5, but
  repeat 5.7 -> 6.8 and never close-up'd 5.6 -> 6.5. Add-on test stage 1 (v266): 158 trigger seeds of 500, empties 0.
- **11:45 UTC 12-10: add-on test stage 1 (c40/read_addon1.txt): v266 vs v260 33.1 -> 31.7 per 2000, -1.4 +- 3.7 (z -0.37)**
  (dev said -5.5: fitted-rule optimism again). Crew 1-2 better (13 -> 6 mistakes: fence runners caught), crew 3-5 worse
  (39 -> 61 raw: held as reported man 7.2 -> 10.2 per 2000, not_threat 0.7 -> 1.6); trigger flights worse 12 / better 13
  = crew flights reshuffle both ways once the path changes. Side conditions pass. Stage 2 per the rule: chain
  c40/chain_addon266_s2.sh (waits for cd2_v260), pooled read c40/read_addon.py 12 -> c40/read_addon12.txt.

## 2026-12-10 14:04 UTC: v260 confirmation FAILED (zip stays v233)
- **Pooled stages 1+2 (c40/read_cd12.txt, 1000 fresh paired day seeds): v246 42.0 -> v260 38.4 per 2000, -3.6 +- 3.7
  (z -0.96)**; stage 1 alone -6.9 +- 4.9, stage 2 alone ~-0.3. Dev read was -11.0 +- 6.0 (n=400): the usual shrinkage.
  By cause (per 2000): no_object 5.4 -> 1.3 (box gate works) BUT "box gate wait never settled" 0 -> 3.5 (lost men);
  held as reported man 12.7 -> 10.7; repeat 5.8 -> 5.4; never close-up'd 4.2 -> 4.7; crew 4 FA 7 -> 15 raw.
  Side conditions all passed (empties 0 FA, night 20/20, landed, coverage 1.0). Package /root/submission_review/
  submission_v260.zip (verified, 10/10 identical) kept but NOT live.
- The fresh-seed day level of the zip (v246 day) is ~42 per 2000 (stage 1 40.0, stage 2 ~44), not 49-54.
- Add-on v266 stage 1 -1.4 +- 3.7 vs v260; stage 2 stopped (cannot ship without v260). v263 (follow-up look) dev screen
  resumed (c40/s263, own 88).
- Lesson (again): day rule bundles screened on ~450 dev seeds at -5..-11 per 2000 shrink to ~-3 on fresh seeds; the
  day part needs a structural change, not more rules, to approach < 20.

## 2026-12-10 14:10-15:10 UTC: research round 6, stand-off-by-day smoke, v271, new pre-registration
- User asked 14:10: "find and run deep research and then update submission ... reduce day's mistake". Report delivered:
  /root/swarm_dev/reports/Daytime patrol structural redesign.md ("See first, count next, report once": covert-first patrol,
  count-first identity ledger, hazard-indexed report/look/drop table; estimates 15-25 per 2000 together, not assured).
- Sim facts: thieves' garments are mostly dark (hoodie/puffer/balaclava 0.05-0.2 grey; 70 % masked) -> appearance re-id
  is weak by design. theft.py: CREW_STYLES tight .4 / loose .4 / split .2; LOOKOUT_SHARE .4 (one man watches 9-13 m inside
  the hole); HOLE_WORK_SHARE .35; ENTRY_S 36 (whole crew in within 36 s of reaching the fence); NEXT_SPOT_M 7-16 (workers
  move on along the cable); NEAR_ROWS 2 / NEAR_SHARE .6.
- score.py: seed = 0.70 detection + 0.20 coverage + 0.10 flight; on empties detection = coverage / (1 + FA). Coverage loss
  is expensive.
- **v270 = night stand-off patrol flown by day (SP_N_ALWAYS 1, model_night200 swapped for dtherm_a/last.onnx), smoke on 40
  stratified dev seeds vs v260: 20 vs 7 mistakes (crew 5: 10 vs 1), coverage mean 0.93 (min 0.41), act p99 up to 650 ms
  -> REJECTED as is.** Lone/crew 2-3 about level; big crews and coverage are the problem.
- **Box gate by range (c40/gate_range.py KEY DIR..; fresh v260 cd1+cd2 reads):** first gate holds < 35 m ground range:
  83, of which 16 thieves with a GOOD box never validly reported (most had heard already) vs 5 non-thief objects stopped;
  >= 35 m: 257 holds, 27 non-thief objects stopped, 5 good-box men lost. (Reads' `true` is an int for a thief, else
  'badbox' / 'dog' / 'none'.) Partial (half-hidden) holds: smaller net, left alone.
- **v271 = v260 + the box gate waits only when the man is >= 35 m away over the ground (SP_QG_NEAR 35; info `qnear`).**
  Smoke c40/sm271 (40 near-gate seeds of cd1/cd2 + 8 controls; compare to c40/sm271_basev).
- **PRE-REGISTERED 15:05 UTC: c40/confirm_day1210.json** (sha256 20f6f51f997cf6e6..): fresh gen1209 rows named by no
  file/list, stage 1 = 1000 day theft seeds (300/340/200/100/60), stage 2 = 1000 more (only if -2.18 < z < 0 at stage 1),
  100 empties, 20 night; same ship rule as confirm_day1209. Candidate to be named before its flights (v271 likely; v263
  follow-up screen c40/s263 still running at own 24). Base arm queued: c40/jobs_ce1b.txt -> c40/ce1_v246 + c40/cen_v246.
- Expected: v260 part ~-3.6, gate part ~-3 -> ~-7 per 2000 vs v246 (power: SE ~3.7 on 1000, ~2.6 on 2000).
- 16:02 UTC: v271 smoke (c40/sm271, biased): 14 -> 7 mistakes, controls 8/8 identical, 0 act errors, coverage 1.0.
  **Candidate v271 NAMED in c40/confirm_day1210.json at 16:02 UTC** (before its flights). Queues: base c40/jobs_ce1b.txt
  (own 40) -> c40/ce1_v246 + cen_v246; candidate c40/jobs_ce1c.txt (own 40) -> c40/ce1_v271, cee_v271, cen_v271; s263 own 8.
  Reader `python3 c40/read_ce.py 1|12` (refuses until complete); waiter writes c40/read_ce1.txt. Stage 2 dirs would be
  c40/ce2_v246 / c40/ce2_v271. ETA stage 1 ~22:30 UTC.
- Identity facts (c40/mate_hold_geo.py on fresh v260): wrong same-man holds of men who end up missed: mostly the reported
  mate B truly >= 16 m away and NOT in the picture (48 decisions) or 4-16 m (22); B in the same picture only 27. First wrong
  hold per missed man: 'look'/'close look' calls with p_same >= 0.9 (look-alike dark clothes), half of them far (>= 16 m
  from the ledger place). Per-sighting identity is information-limited -> needs count-first / joint reasoning.
- Unsure holds at < 35 m: 29 of the men were ALREADY reported (a report would be a repeat) vs 13 saveable: leave unsure alone.

## 2026-12-10 16:45-17:10 UTC: side ideas checked while the v271 test flies (all on fresh v260 logs cd1+cd2 unless said)
- **v272 = v271 + 3x lens for close-ups of men < 35 m (SP_LENS3_M 35; lens-aware geometry via self.zoom_vfov)**: smoke
  c40/sm272 vs c40/sm271 on the same 48 biased seeds: 6 vs 7 mistakes = level. Pictures with >= 2 thieves 13 % -> 29 %,
  crews 4-5 better (-4), BUT the close-up net scores 3x pictures lower (median p 0.90 -> 0.82; p >= 0.6 share 0.95 -> 0.86)
  and weakly seen lone/pair men are lost (+4). Would need a close-up net trained on 3x near pictures. Not screened.
- **Lower report threshold near (< 35 m): DEAD.** p in [0.5, 0.6): 10 men saved vs 45 non-thief objects on theft flights
  + 3 per 100 empties; [0.4, 0.5): 7 vs 46 + 6 per 100 empties.
- **Look back before far same-man calls: DEAD.** Calls with the ledger place >= 16 m away: 1485 right vs ~65 wrong (98 %).
- **One-man-one-figure rule inside a picture: DEAD** (c40/pic_dupes.py): only 9 pictures per 1000 flights have two figures
  taken for the same ledger man, and no pick rule wins (worse look: 0 saved / 4 FA).
- **Fence watch (v266) by crew** (add-on stage 1, 158 trigger flights): crew 1-2: 8 -> 1 mistakes; crew 3-5: 21 -> 32.
  No start-time split separates them (no other figure within 25 m and nothing reported yet: 12 -> 13).
- Whole crew in one close-up: only 25-43 % of crew flights; missed men concentrate where it never is.
- Repeat cases: diverse (as before), no single rule.
- 17:51 UTC: **v263 follow-up look, unbiased dev screen (c40/read_s263.txt, 453 seeds, 450 trigger flights): 34.6 -> 32.9,
  -1.7 +- 4.2 (z -0.41)**, 0 errors. Too small to confirm alone; not pursued.
- 3x diagnostic (v272x, 303 thief pictures): the 3x score drop is a SCALE effect: the picture's middle re-read at 2x size
  gives median p 0.82 -> 0.91, p >= 0.6 share 0.83 -> 0.92 (best of both 0.97); 40 of 50 weak pictures recover. Close-up net
  73 ms per run on the loaded machine; act p99 unchanged with one extra run.
- **v273 = v272 + `_reread3` (3x picture's middle read again at 2x, merged by IoU > 0.45, surer score + its box;
  SP_LENS3_REREAD)**; reads log `lens: 3`. Smoke c40/sm273 on the 48 sm271 seeds.

## 2026-12-10 19:20 UTC: 3x group-picture variants v272 / v273 REJECTED on the smoke
- v273 (v272 + 3x picture's middle read again at 2x and merged) on the 48 sm271 seeds: 9 mistakes vs v271 7 vs v272 6.
  Scores did come back (near thief reads: p median 0.89, p >= 0.6 share 0.96, like 7x) and pictures with >= 2 thieves
  doubled (13 % -> 27 %), but nothing was gained and new failures appeared: (a) the re-read lifts non-thief objects
  too (seed 2216...: 0.41 on 7x -> 0.665 on 3x, reported, no_object); (b) figures are half the size on 3x (20-30 px
  wide at 25-30 m), the look rule then calls a reported man new (p_same 0.1-0.2) -> repeats (2 flights); (c) the usual
  wrong same-man holds stay. Crew 4-5 gain of v272 (-4) was noise (v273 crew 4-5 = v271). Do not pursue 3x by day.
- Lesson: bigger pictures of the crew do not fix identity; the look rule needs the 7x figure size.

## 2026-12-11 01:55 UTC: confirm_day1210 stage 1 read, stage 2 flying; oracle bound arms
- **Stage 1 (complete, c40/read_ce1.txt): v271 vs v246 46.2 -> 40.6 per 2000, -5.6 +- 3.3 (z -1.73)** -> rule: stage 2.
  By crew (mistakes base -> cand): 15 -> 18 / 37 -> 31 / 38 -> 32 / 42 -> 25 / 28 -> 28. Side: empties 1 FA per 100, night
  20/20 identical, coverage 0.9997, not landed cand 1 (base 2; look at it at the pooled read), act p99 worst 324 ms (loaded).
- Stage 2 started 01:55 UTC: c40/jobs_ce2b.txt (v246 -> c40/ce2_v246), c40/jobs_ce2c.txt (v271 -> c40/ce2_v271), sched2 own
  36 each (44 once the oracle part ends); pooled read `python3 c40/read_ce.py 12` -> c40/read_ce12.txt. ETA ~11:00 UTC.
  SHIP only if pooled z <= -2.18 and side conditions hold; then package v271 as in the plan above.
- **Oracle bound arms (DEV ONLY, never package): v260d = v260 + thieves that cannot hear (marker file DEAF), v260o = v260 +
  true who-is-who at every close-up decision (harness hook), v260od = both.** Harness orc/dbg/collect202.py (wraps
  dbg/collect202.py), scheduler c40/sched2o.py (its flights count toward the same total), seeds c40/oracle_seeds.json
  (all 49 dev seeds of c40/dd1_v260 with a mistake = 53 mistakes, + 182 clean controls), reader `python3 c40/read_orc.py`
  (stratified estimate per 2000; base 38.1). Part A = the mistake seeds (c40/jobs_orc_a.txt, 147 flights) flying; part B =
  controls (c40/jobs_orc_b.txt, 546 flights) not started. Smoke on one crew-3 seed: deaf -> nobody hears; id oracle -> 23
  calls, 3 overrides, the repeat gone. Purpose: decide whether a quiet (stand-off) design or an identity redesign has headroom.
- Upstream swarm 6.2.0 (11-25/26) checked: no Sentinel rule change; local simulator still valid.
- A session restart killed the waiters (not the flights: schedulers run under setsid nohup). After any restart: check
  counts in c40/ce2_* and re-arm the waiters.

## 2026-12-11 05:35 UTC: user said "stop above step" -> stage 2 PAUSED; oracle part A result
- Stage 2 of confirm_day1210 paused at 410 + 410 of 1000 + 1000 flights (own caps of c40/jobs_ce2b.txt / jobs_ce2c.txt set
  to 0; flights in the air finish; schedulers PIDs 3888728 / 3889153 idle). RESUME only when the user says so: write 44
  into both .own files (or restart `sched2.py JOBS 88 44` if the schedulers are gone); then `python3 c40/read_ce.py 12`.
  Not read (stage incomplete). Zip stays v233. (My reading of the user's words: the running flights; the git push was
  already done by the user. Asked the user to say if only git was meant.)
- **Oracle part A (49 dev seeds where v260 erred, 53 mistakes; clean controls NOT flown, so these are optimistic):
  deaf thieves 53 -> 13 (est. 9.4 per 2000 vs base 38.1); true who-is-who 53 -> 33 (23.5); both 53 -> 4 (2.8).**
  394-512 oracle calls, 36 overrides, 11 unlabels; all landed, coverage 1.0. Reading: hearing reactions are the bigger
  day lever (3/4 of the mistakes on these seeds vanish when nobody hears), identity the smaller one (lone-thief mistakes
  13 -> 13 untouched, as expected). A quiet day patrol (reports from beyond hearing range, loud coverage sweep last) is
  the design with headroom; part B (controls, c40/jobs_orc_b.txt) would firm the numbers up.
