---
name: sentinel-crew-identity-1208
description: "2026-12-08 replay on the 880 fresh v223 flights: every missed crew man had report-quality frames; blocked by held 16 / track taken 12 / fence 7 men; perfect tracking = 55.5 -> 40.8 per 2000; line-of-sight merges (tall 2.5 m boxes) swap identities; head-count rule failed"
metadata:
  node_type: memory
  type: project
  originSessionId: 4f0303d0-78c2-4634-b7c0-66288019697e
  modified: 2026-12-08T06:36:19.650Z
---

Replay of v228's night rules (agent v234 = src25 flags off) on c40/k223_t + k223_e (880 flights). Re-weighted to the
crew mix the replay gives 55.5 per 2000 (the real flights 51.4). Tools in dbg/an1208/: rp_crew.py (replay by crew,
re-weighted), rows_missed.py (what blocked a missed man's good frames; needs RP_ROWS=1), crew_det.py (detection quality
per frame), trace_flight.py AGENT DIR SEED T0 T1 (frame-by-frame tracks + truth), arm_mech.py (per-arm mechanism read-out).
- Detection is NOT the limit: all 42 missed crew men had frames with a man box, score >= 0.8, >= 20 px, IoU >= 0.5
  (1706 frames). Main blocker per man: held 16 (a reported man out of view could have walked there), taken by a reported
  man's track 12, fence 7 (sight-line stretch crosses the fence), wait/mixed/dog 6.
- RP_ORACLE=1 (perfect frame-to-frame association; fixed 2026-12-08 to patch _associate2 too, earlier it was a no-op with
  SP_N_TRK=1): 62 -> 48 replay mistakes, re-weighted 55.5 -> 40.8; repeats 12 -> 4, crew misses only 42 -> 37.
  So tracking is worth at most ~15 per 2000; the rest needs views (men out of the picture, fence stretch).
- Swap mechanism (seed 1660108849, crew 3): two men in one line of sight give ONE tall box (hm 2.4-2.7 m vs 1.7-2.0,
  IoU 0.3-0.5 with each) for ~5 s; the reported track rides it and leaves on the wrong man -> 1 miss + 1 repeat.
  Without an appearance cue the split is a coin flip (any decision rule = 1 expected mistake); only a different view
  (sideways move ~35 deg at 70 m gives ~13 px separation) prevents it.
- SP_N_HEAD=1 (no report once reported men >= most sure separate figures seen in one frame): 62 -> 66 (blocks 8 real
  men to save 4 repeats). FAILED, do not retry. SP_N_COUNT=1 on k223: 63 (neutral).
- Crew-3 example 1224867627: man stood just inside the hole 13 s with s 0.82-0.93, 25 px, blocked by fence
  (drone at the dock 68 m away, along-sight stretch +-2.5 m crosses the fence), then 'wait' (sync with a mate still
  'fence'), then left the picture and was held.
- Held frames of missed crew men (dbg/an1208/held_who.py): the reported man who explains the hold is OUT of the picture
  in 87 %. All held report-quality figures (HW_ALL=1): 95 % are reported men at every distance/time bucket (>= 40 m away
  still 94 %) -> the hold cannot be relaxed; only views help.
- Swap guard by simple cues (dbg/an1208/swap_scan.py): 66 swaps in 91,716 reported-track frames (all crews 2+); best rule
  (rival track in the gate and gap > 0.6 s) is 14 % precise (needs > 50 %) -> cutting tracks on cues FAILS, not pursued.
- Crew watch mechanism (dev flights, crews 2+, lighthouse after 1st report): inside men in the picture v228 46 %, v231 62-65 %,
  v232 61 %, v233 54 %; out-of-view men are mostly far off-axis (median 50 deg): in 45 % of frames the men span more than
  34 deg from the station, in 10 % the hole (rank 2 for up to 160 s) breaks the fit; N_CREW_FOV was 38 > 35.8 deg HFOV.
  -> v237/v238 (night_src27: SP_N_CREW_FIT back-off + SP_N_CREW_HOLE quiet hole after reported men + FOV 34).
- Sideways look (SP_N_CREW_SIDE, v235/v236/v239) NEVER fired in src26-29: logging flights (v235d) showed every request
  rejected by the earshot guard (straight chord to the new station sags r(1-cos(a/2)) = 1.4-2.3 m nearer than now, limit
  was 1 m) or by the fence. Fixed 2026-12-08 06:00 in n200/mk30.py -> night_src30 (allow the sag; try 0.6 x angle when
  both full sides fail): smoke 4 seeds -> 7 moves, same mistakes. Sim: a thief reacts once, on first coming within his own
  hearing distance (theft.py), so being 2 m nearer when already inside does not matter. Lesson: smoke-check that a new
  move actually fires (log counters) before a dev screen.
- DEV SCREEN 2026-12-08 06:33 (204 fresh seeds stratified by crew, c40/dcrew_*, read dbg/an1208/cmp_dev2.py): re-weighted
  diff vs v228 per 2000: v231 aim -0.9 +- 5.1, v232 aim+hold -1.6 +- 5.2, v233 aim+hold+near50 -11.2 +- 7.1 (z -1.56;
  level 40.0 -> 28.9; tight 19->12, split 11->6, loose 19->21). Aim alone does nothing; standing nearer does. v233 costs
  coverage on crews (re-weighted ~0.06, crew 5 0.94 -> 0.60) = ~0.002 score vs ~0.028 gain. Rule picked base v233,
  follow-up v239 (v233 + fixed side) -> c40/dside_v239; chain_dconf then names the candidate and runs stage 1.
  In-picture share of inside men: v228 45 %, v231 65 %, v232 63 %, v233 53 % -> more men in the picture did NOT cut
  mistakes; standing nearer did (bigger figures, shorter along-sight stretch past the fence, fewer merges). Next lever to
  screen: a nearer station (40 / 35 m) after the confirmation frees the CPUs.
- CONFIRMATION STAGE 1 (2026-12-08 11:01 UTC, 400 fresh theft nights + 100 empties, cmp_conf1208.py 1): v233 vs v228
  re-weighted -10.3 +- 6.3 per 2000 (z -1.64 > -2.18) -> RULE STAGE 2 (c40/jobs_conf1208_s2.txt, 800 flights, chained after
  the quiet-machine timing check c40/time233.sh). Empties 0 FA/100, all landed. By crew: 1: 1->0, 2: 13->12, 3: 35->28,
  4: 41->28, 5: 29->32. Coverage drops on EVERY crew size (lone 0.980 -> 0.914, crews 0.96 -> 0.80-0.89); plain seed score on
  theft nights -0.0094/night (-0.0019 of final), mistakes alone +0.025 under x5.
- STAGE 2 / SHIP RULE (14:38 UTC 12-08): pooled 800 theft nights v233 vs v228 re-weighted -13.2 +- 4.6 per 2000, z -2.88 ->
  SHIP; by crew 2: 37->27, 3: 63->47, 4: 78->66, 5: 63->57, 1: 4->3; empties 0 FA. Packaged /root/submission_review/submission_v233.zip
  (sha 180768d9e7dd, verify ok); zip identity flights c40/jobs_k233_fin.txt before the swap.
- LEVELS on all 800 test nights (re-weighted per 2000): v228 60.4 +- 5.9 (s1 53.0, s2 67.7), v233 47.2 +- 5.3 (s1 42.7,
  s2 51.7); quote ~47 for v233's night, not 42. Expected total with day ~54: ~101 mistakes -> ~0.73.
- TIMING (d) PASSED for v233 11:22 UTC (c40/time233): 0 strikes, worst window 476 ms at x1.14+10 ms (machine slower today,
  speed factor 0.96-1.03, so that is conservative). Stage 2 started 11:22 UTC, ~3.5 h.
- v233 MISTAKE KINDS (stage-1 flights, re-weighted per 2000, total 42.7; scratchpad miss_kinds.py / miss_why.py logic: match
  dets to tframes labs by IoU >= 0.3, det field q[11] = agent's no-report reason, q[9] = track id vs nlog 'report' ids):
  missed 31.4 (seen clearly but not reported 29.8, always < 20 px 1.6, detector weak ~0) + FA 11.3 (repeat 9.1, no_object 2.2).
  Missed-with-good-frames by main reason: on a reported man's track 7.9, held 5.4, short 3.4, free track not pressed 3.4,
  fence 3.2, big (merged tall box) 3.1, dog 2.3, wait 0.6, edge 0.5. 63 of 72 stood >= 6 m from any reported mate (truth),
  66 of 72 during the lighthouse watch, 40 had > 50 good frames. -> identity (taken+held+big+repeat) ~25 of 42; evidence
  rules (short/fence/pressed/wait/edge) ~11; class (dog/no_object) ~4.5. v228 same split: good-frames-missed 36.0, repeat 14.0.
- The post-228 s crew HOLD (stage-1 flights): fires on 27 % of lone, 29 % crew-2, 43-53 % crew 3-5 nights, ~60 s, costs
  0.21-0.28 coverage on held nights; yields 0 valid on crews 1-2 and 13 valid + 3 FA on crews 3-5 (re-weighted 4.8 valid,
  1.2 FA per 2000). Trigger = any unreported track (hits >= 3, best >= 0.6) near the crew within 20 s, which on lone nights is
  the reported thief's own broken track. So v233's gain comes mainly from the 50 m station before 228 s.
  Gating the hold on reported men is NET NEGATIVE (checked 11:30 UTC): the hold's valid reports come from nights with only
  1-2 men reported at 228 s; men>=2 loses 2.5 valid/saves 0.5 FA per 2000 for ~0.0014 score of coverage, men>=3 loses 4.2/
  saves 1.2. 115 of 147 holds are wasted (all men already reported) but nothing on board tells them apart; only a better
  trigger (e.g. more separate figures in one frame than reported men) could, untested.
See [[sentinel-crew-mix-bias-1208]], [[sentinel-replay-identity-1207]], [[sentinel-night-research2-1207]].
