---
name: sentinel-v161-far-wait-1204
description: "HOLD-OUT FAILED 12-05 (v161 -4.6 +- 8.8, v163 -2.7 +- 9.1 per 2000; submission stays v100, official v100 score 0.5784 = 114 missed + 45 FA). 2026-12-04 afternoon - v160/v161 = v151 night thermal sweep on EVERY night + \"no night close-up from over 55 m\" (kills the sweep's repeats); dev -38 % mistakes; hold-out h1 (c40/confirm161.json) running; v162 = + night fence watch (dev test); route probe results"
metadata:
  node_type: memory
  type: project
  originSessionId: 4f0303d0-78c2-4634-b7c0-66288019697e
  modified: 2026-12-04T16:37:01.515Z
---

User request (2026-12-04 ~14:50 UTC): "improve current v100. First find the best moving line, then reduce missed men."

**Why the thermal sweep (v151) made repeats:** traced on fd_v151 (350 fresh dark) and al_v151 (315 dim/moonlit dev, sweep forced on with
SP_DARK_LEVEL=9): 17 of 25 and 18 of 19 traceable repeats involve a night close-up from >= 55 m (far first report whose look
never matches near looks, or a far second look against a near reference). Men first reported from >= 80 m were reported again
42 % / 22 % of the time (2-6 % nearer); 6 of 11 no_object came from 55-80 m. Calibration of p_same itself is fine (no threshold fix).

**v160 = v151 + FAR_WAIT/FAR_NIGHT_M 55** (no close-up asked for at night while the track was last seen from > 55 m, runners
exempt; plus a pre-identity far defer that almost never fires). v161 = v160 with DARK_LEVEL default 9 (sweep on every night);
package pkg/v161 (mk_pkg). Day code path = v100.
- Dev result (233 flights before the queue was stopped, cmp: `python3 dbg/an1204b/cmp3.py v160`): 217 night theft seeds:
  v100 81 mistakes -> v151 67 -> v160 50 (dark 52 -> 29, dim 15 -> 10, moon 14 -> 11); FA 8 / 23 / 8; 16 empties 0 FA.
  DEV seeds (rule designed on v151 logs of the same seeds): optimistic.
- v160's remaining dev misses (42): fence 11 (confirmed OUTSIDE at the fence 1-27 s before stepping in, then he hears the
  drone the instant he is inside: runs / hides; never looked at again), held 6, hid 6, ran 8, unsure 5, not confirmed 4.

**HOLD-OUT h1 (started 16:31 UTC, ~4-5 h): plan + pre-registered rule in c40/confirm161.json**, queue c40/queue_h1.txt
(run_queue5, P 90), dirs c40/h1_v161 (packaged candidate) and c40/h1_v100 (packaged v100 on the fresh theft seeds).
150 fresh dark + 110 fresh dim theft (both agents), 350 dev moonlit theft never flown by v151/v160 (v100 logs from a100 /
f5_v100 / f6_v100, dirs in the plan), empties 80 dark + 80 dim + 130 moon fresh + 39 moon dev (candidate only). 1199 flights.
SHIP if total per 2000 <= -2 se and candidate FA on all empties <= 2. Reader not yet written: weights in the plan
(theft 80.4 / 80.2 / 239.4, empties 120.6 / 120.3 / 359.1). Do not read before complete.

**v162 = v161 + night fence watch** (existing WATCH code: stand off out of earshot ~43-52 m, re-zoom, report once 2.5 m
inside; new WATCH_DAY 0, and after a watch that reported: linger by the man for near looks, SP_WLINGER). Dev test
c40/queue_v162.txt -> c40/al_v162, fd_v162 on the 240 seeds v160 flew (compare with cmp3-style pairing vs al_v160/fd_v160).
Earlier sessions: the fence watch "never showed a reliable gain" in the v82-v103 regime (far reports -> repeats, day hurt).

**Route probe (geometry, dbg/collect_probe_r.py + viz/probe_lines.py, c40/pr2_*):** share of night men detectable (thermal >= 20 px,
2 frames) before they hear: v100 lanes TW -45: 13 %; sweep T -33 weave: 60 %; T -20: 68 %; long lanes + ring 62 %; short lanes
+ ring 64 %; lighthouse 120 s at the dock then two rings: 80 %. Day (wide >= 20 px): every line 46-55 % (route is not the day
lever). Final table: rerun viz/probe_lines.py on c40/pr2_*.

**18:10 UTC update.** Route probe FINAL (90 night seeds / 157 men, seen-first %): v100 16, TW33 37, sweep -33 (v161's line) 48,
-25 57, -20 61, short lanes + ring 60, long lanes x2 (sp 39, -25) 67, two rings 52 (never 20 %), lighthouse 120 s + two rings 76.
Day (90 seeds): every line 39-56 % (v100 52) -> route is not the day lever. With the 55 m close-up limit the flatter tilts
and the lighthouse mostly add unusable far sightings: kept for a later round.
- v162 dev FINAL (224 theft seeds vs v160): 53 -> 46 mistakes (missed 45 -> 35, FA 8 -> 11; z -1.4); the watch FOUND 10 of
  the 11 fence men (+5 others) but lost 5 and added 3 repeats. During watches (36 seeds): holds 13 right / 11 WRONG; the
  wrong ones have single-look d median 1.22 (min 0.48), right ones <= 0.79: tracks swap between men bunched at the hole and the
  same-man rule over-trusts place there.
- v163 = v162 + WATCH_CREW 1 (existing rule: a man reported while watching is not a sighting within 40 s whose look is
  d >= 0.9 from his) -> dev test c40/queue_v163.txt (QP 91 so it shares slots with h1; a queue with a HIGHER limit than h1's
  starves h1 completely - that cost h1 an hour). Compare: python3 dbg/an1204b/cmp2.py v160 v163 (and v162 v163).
- Hold-out reader: python3 dbg/an1204b/read_h1.py (progress only until complete). h1 at 215/1199 at 18:09; ETA ~22:40 UTC.
- Plan after h1: if v161 passes -> ship v161; if v163's dev is clearly better than v162/v160 -> fly v163 on the SAME h1
  seeds (candidate only, ~939 flights) as h2 and compare with v100 and v161 there.

**19:15 UTC update.** v163 dev FINAL (223 theft dev seeds): v160 53 -> v162 46 -> v163 42 mistakes (v163 - v160: missed 45 -> 33,
FA 8 -> 9, z -2.1; v100 on these seeds ~81). pkg/v163 built (mk_pkg). **h2 = pkg/v163 on the h1 seeds**, chained to start when
h1's runner ends (c40/chain_h2.sh, queue c40/queue_h2.txt -> c40/h1_v163 + day identity c40/id2_v161 / id2_v163 on 6 a100 day
seeds); plan + rule c40/confirm163.json: v163 replaces v161 only if it passes the same rule vs v100 AND the paired total
v163 - v161 is negative. Readers: `python3 dbg/an1204b/read_h1.py` (v161) and `python3 dbg/an1204b/read_h1.py v163 v161`.
h1 at 367/1199 at 19:12 (ETA ~22:10 UTC), h2 ~939 flights after it (ETA ~01:30 UTC 12-05).
Leaderboard 18:30 UTC: model 1529 (v100, uid 46) still PENDING_BENCHMARK; typical wait 5-45 h; score to beat 0.9788.

**HOLD-OUT RESULTS (complete 2026-12-05 ~01:30 UTC; read 02:15): BOTH FAILED the pre-registered rule. Submission stays v100.**
- h1 pkg/v161 vs v100 (`python3 dbg/an1204b/read_h1.py`): TOTAL -4.6 +- 8.8 per 2000 (z -0.52).
  dark 150 seeds: 52 -> 41 (-0.073 +- 0.061/seed); dim 110: 25 -> 18 (-0.064 +- 0.045); MOON 350: 59 -> 64 (+0.014 +- 0.025;
  missed 37 -> 48, FA 22 -> 16); empties: dark 2 FA / 80 (no_object, wrong_class), dim 0 / 80, moon 0 / 169. Coverage 1.0, all landed.
- h2 pkg/v163 (`read_h1.py v163 v161`): TOTAL -2.7 +- 9.1 (z -0.29); v163 - v161 = +1.9 +- 4.6 (the fence watch + crew rule gave
  NOTHING on hold-out: dark 41 -> 42, dim 18 -> 18, moon 64 -> 66 with 25 seeds changed 13 better / 12 worse).
- Day identity: pkg/v161 and pkg/v163 give v100's verdicts on 6/6 day seeds.
- Lesson (again): dev gains of -38 % (v160) and -48 % (v163) on the seeds the rules were designed on shrank to ~-3 % on
  hold-out. Even a rule that "removes a traced mechanism" must be judged only on untouched seeds. The dev set was also dark-heavy.
- What is probably real: the thermal sweep helps DARK and DIM nights only. Pooled with v151's fresh dark test: dark theft
  about -0.08 +- 0.034 /seed, dark empties ~+1.3 % FA; a darkness-gated sweep (dark + dim) is worth about -10 +- 5 per 2000
  (x5 ~+0.02), not proven as a gated agent, not worth a hotkey. On moonlit nights (60 %) thermal-only loses men.
- **OFFICIAL v100 score (model 1529, uid 46): 0.5784, rank 111 of 151, evaluated 2026-12-04 21:39 UTC; run totals: 2000 seeds,
  2000 clean landings, 0 timeouts, 114 missed, 45 false alarms** (= 159 mistakes; our local estimate was ~155: the local
  evaluation is calibrated). Champion 1526: 5 missed, 5 FA, 3 timeouts. Median scored model 0.80.
- Next idea being built (v170): the TIMING of the line - stay docked (nobody hears a docked drone), take off late and fly ONE
  pass that ends at the dock, so every man is met once (no second-pass identity: holds + repeats are ~1/3 of v100's mistakes).

**How to apply:** if h1 passes -> timing check on idle cores (dbg/an1204/timing_dark.sh), `swarm model verify`, copy to
/root/submission_review/submission_v161.zip, then Submission/submission.zip (v100 backup exists); a NEW hotkey is needed to
submit (uid 46 used). Related: [[sentinel-dark-weave-1204]], [[sentinel-eval-bias-lesson]], [[sentinel-route-probe-1204]]
