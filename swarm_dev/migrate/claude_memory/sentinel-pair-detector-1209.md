---
name: sentinel-pair-detector-1209
description: 2026-12-09 night work after v233 - v243 crossing resolver REJECTED; close-pair bound -9.5 per 2000; crowd fine-tuned net separates pairs but v244 REJECTED (+18.8: 2x false boxes in flight); v246 = new net + score map flying
metadata:
  node_type: memory
  type: project
  originSessionId: 4f0303d0-78c2-4634-b7c0-66288019697e
  modified: 2026-12-09T14:10:57.581Z
---

Continues [[sentinel-entry-counting-1208]] and [[sentinel-crew-identity-1208]]. Live local zip = v233 (night ~47 per 2000).

**Crossing resolver v243 (n200/mk31.py, SP_N_XRES): REJECTED.** Two tracks that met and parted, swapped back by motion
before the meeting + report hold. Replay stage-1 flights 43.4 -> 41.3, but stage-2 flights 48.6 -> 49.7 (oracle swap
decisions too: 49.0). Keep/cross by motion AUC only 0.77. Do not retry.

**Replay tool additions (dbg/an1207/replay_id.py):** sets c1208 (stage 1) and c1208s2 (stage 2, 400 flights);
RP_XLOG / RP_XORACLE (crossing decisions vs truth), RP_XHIST (per track id the true man per frame), RP_JOINLOG (joins
onto reported tracks with features + truth, births beside reported tracks), RP_ORACLE_MODE=all|take|swap and
RP_ORACLE_REP=1|2 (identity now follows each join, RP_ORACLE_FOLLOW=1 default), RP_PAIRDET=1 (bound: every man of a
touching pair gets his own box; RP_PAIR_PX 14, RP_PAIR_GAP 4). Scratch tools: rw.py (stage 1+2 crew map), idchg.py,
joins_an.py, xtrace.py (one seed, tracks frame by frame).

**Bounds on stage-1 flights (per 2000, v233 = 43.4):** perfect tracking 26.6; only around reported men 27.9; takeovers
only (track's man not in picture) 32.0; swaps only 40.0. Of 375 wrong joins onto reported tracks, 237 happen when the two
men's judge boxes TOUCH/OVERLAP in the picture, 126 with both apart, 12 with the man out of view. Shipped net finds both
men of a touching pair 30-80 %, overlapping 2-36 %, IoU > 0.2 never; decoder changes (plus window, twin 0.6) change
nothing - the heat map itself merges them. Lone men 98 %.
**Perfect close-pair detector (RP_PAIRDET): stage 1 43.4 -> 31.6, stage 2 48.6 -> 41.3 (~ -9.5 per 2000)** = the
largest realisable lever found after v233.

**Started 2026-12-09 ~02:12 UTC:** data/run_genx.sh -> dbg/an1209/gen_crowd.py renders night thermal frames of crew
pairs within 4 m (70 % of views along the line through them), 90 val seeds (data/genx_val) then 800 train seeds
(data/genx); seeds from seedpool/gen1209 night crews 2-5, not in c40/used_seeds_1208.json nor d9 (lists
data/genx_seeds.txt, data/genx_val_seeds.txt - add them to the used list before any confirmation). ~3 min per seed.
Fine-tune script train_crowd.py (= train_ext.py + --crowd GLOB --crowd_frac P), init models/therm_w25/best.pt
(= shipped model_night200.onnx). Offline check dbg/an1209/eval_pairs.py MODEL "GLOB" (both-found on close pairs, lone
recall, split-in-two, false boxes); regression on gent2 (never used by therm_w25) with dbg/eval_far.py.
Plan: v244 = v233 + fine-tuned net -> dev flights on the d9 seeds (c40/d9_v233 baseline, 580 crew-heavy nights) ->
fresh two-stage confirmation.

**Results 2026-12-09 (all 800 renders done 04:20 UTC):**
- models/therm_crowd_a (311 seeds, frac 0.3, 6000 it, 13 min) and models/therm_crowd_b (800 seeds, 8000 it, 25 min).
  genx_val (90 seeds), shipped -> b: touch both 61 -> 88 %, overlap 30 -> 84 %, IoU>0.2 1 -> 34 %, lone 90.2 -> 94.8 %,
  split-in-two 60 -> 79, false boxes 371 -> 779. gent2: recall up in every size band.
- **v244 = v233 + crowd_a: REJECTED** on the d9 dev set (580 paired nights): +18.8 +- 7.0 night mistakes per 2000
  (z +2.7), crew 2 missed 11 -> 27. Cause: in FLIGHT the new net gives ~2x false person boxes at every score (scan frames
  18.5 vs 9.5 per 100 at 0.3, 2.45 vs 0.98 at 0.5) -> fence 'look' trips 4.9 -> 7.7 per night, look time 24 -> 38 s,
  tracks 74 -> 109, coverage down. Offline sets (c62_val, gent2) showed only 1.2-1.4x: offline false-box rates do NOT
  transfer to flights - measure them in flight logs (nframes dets vs tframes labs, same index).
- At MATCHED flight false rates the new net still finds more men (scan frames: 6-14 px 53 -> 63 %, 14-30 px 90.0 -> 93.6 %).
- v245 (raw crowd_b) flights stopped unfinished. **v246 = v233 + crowd_b + person-score map** (n200/mk32.py, SP_N_SMAP,
  map fitted on v233/v244 scan-frame false rates, e.g. 0.375->0.305, 0.5->0.42, 0.8->0.76) flying c40/d9_v246 from
  07:25 UTC. Tools: dbg/an1209/calib_fp.py, scratchpad flightfp.py / flightfp2.py.
- **v246 d9 result (580 paired, 09:52 UTC): +0.6 +- 6.4 per 2000** under the crew mix. Map worked (fence looks 4.8 vs
  4.9/night, tracks 71 vs 73). Per night: crew 1 +0.033 +- 0.023, crew 2 +0.019 +- 0.027, crew 3 -0.087 +- 0.041,
  crew 4 -0.183 +- 0.090, crew 5 +0.025 +- 0.107. Small-crew coverage 0.929 -> 0.906. The two crew-1 losses look like
  path chaos (a repeat; a man seen earlier but never reported). Small-crew check started 10:07 UTC: c40/dev1209b.json
  (200 crew-1 + 200 crew-2 fresh nights, excluded used/d9/genx) v233 vs v246 -> c40/d9b_v233, c40/d9b_v246.
- **Small-crew check (c40/dev1209b.json, 400 fresh nights, done 13:30 UTC 12-09):** v246 vs v233 -2.9 +- 5.3 per 2000
  (crew 1: 2 -> 5 mistakes, crew 2: 30 -> 22). Pooled with d9 (980 nights): ~ -5 +- 4.7 per 2000 (z ~ -1.1). Verdicts over
  all 980: valid 2157 -> 2181, repeat 32 -> 24, no_object 5 -> 3; the crew-1 losses are path chaos (no mechanism found).
  Not sent to a confirmation alone (power too low for a ~5 gain); v246 kept as the base for the next night change.
- **Replay decomposition of v246 (980 d9+d9b flights, replay_id.py set "d9:v246", re-weight scratchpad rw9.py; 964/980
  flights reproduced):** plain 42.6 per 2000 (missed 36.2 + FA 6.4); perfect frame-to-frame tracking (RP_ORACLE) 36.5;
  report bar lowered (SP_N_REP 0.8->0.68 with N_REP_LO) 42.4-43.1 = nothing (blocker moves to 'small'); no hold rule
  (RP_NOHELD) missed 19.1 but FA 618; no hold + oracle missed 16.9 -> ~17 per 2000 of men are not reportable from the
  current views at all (score/dog/short/small/fence), ~19 misses + ~6 FA are who-is-who decisions (held/taken) that
  only re-identification across out-of-view gaps or keeping reported men in view could fix. Night < 10 is NOT reachable
  by reporting rules; it needs both perfect re-id and better views.
- **Hold rule cannot be relaxed (again):** RP_HELDALL=1 (replay_id.py, logs every held report-quality figure): 51,255
  held frames, 92 % truly reported men in every bucket of distance to the nearest unseen reported man (0-45+ m) and time
  unseen. Held missed men: explaining man unseen 96 s median, truly 45 m away, mostly working (cutting/pulling cable).
- **Camera after the 1st report (v246, crews 2+):** inside reported men in the picture 34 % of frames; lighthouse frames:
  crew wider than the 35.8 deg picture 49 % (crew 2: 37 %, 5: 66 %), fits but camera elsewhere 19 %, all in 32 %;
  median distance 44 m. Missed men's clear frames: 89 % lighthouse, 87 % first clear before 228 s (loop not the cause).
- **v247 = v246 + crew sweep** (n200/mk33.py, SP_N_SWEEP / _A 2 s / _B 1 s): when crew points do not fit and no rank<=1
  point (focus / fresh unreported figure), alternate main window and the window of the points left out. Smoke 12 crew
  seeds (c40/smoke_v247): sweep fires 9/12, same mistakes, act p99 ~215 ms, coverage drops on some nights (hold longer).
  Dev flights c40/d9_v247 started 14:12 UTC 12-09; compare with cmp_plan.py vs v246 and v233.
- **Missed-man funnel on d9 v233 (158 missed crew men, scratchpad funnel1209.py / funnel_pre.py / fullframe.py):** 154 were
  detected (s >= 0.3, IoU >= 0.5), >= 14 px, clear of mates (gap > 4 px) AND inside the fence in some frame; only 4 never.
  Of those, 31 were clear before the night's first report, 32 within 10 s after, 91 only > 10 s after -> the loss is
  who-is-who across time, not detection. Judge (swarm/.../solar_patrol/reports.py judge): report valid only if the man is
  inside at that frame (else not_threat), judged on the frame the report names (so several boxes from one frame are safe).
  Best single frame (all clear+inside men of one frame reported) bound = 41.5 vs v233 44.7 per 2000 -> snapshot idea
  alone is worth ~3; crews 4-5 are all clear+inside in one frame only 64 % / 48 % of nights.
- Size limit: v233 is 49.59 MB of the 50 MB limit, so two night nets (scan net + close net) do not fit without int8.

**Why:** identity errors are half the night mistakes and the thermal look cue is closed ([[sentinel-dark-weave-1204]]);
separating men in the detector removes the merges that cause them.
**How to apply:** treat the -9.5 as an upper bound; a detector gain must show in flights (earlier detector gains often
did not carry into patrol scores).

**v247 RESULT (2026-12-09 16:41 UTC): REJECTED.** d9 580 nights vs v246: +2.4 +- 1.5 mistakes per 2000 (z +1.60); by crew per
night: 1 +0.000, 2 +0.013 +- 0.009, 3 +0.006 +- 0.014, 4 +0.033 +- 0.023, 5 -0.037 +- 0.028; coverage falls (crew 3 0.868 -> 0.822,
crew 4 0.818 -> 0.742) because the sweep keeps the camera off the park. Sweeping the camera between the two halves of a crew
wider than the picture does not help: do not retry. Night state: zip = v233; v246 (new net + score map) remains an
unconfirmed ~-5 +- 4.7 candidate, not shipped.
