---
name: sentinel-night-candidate-1207
description: "Night candidate after v215 - v223 (stand-off every night + new tracker + no-wait rule), build/bake chain, replay numbers, fresh-seed confirmation k223 (plan, files, rule), coverage cost of the stand-off patrol; day test d171 result"
metadata:
  node_type: memory
  type: project
  originSessionId: 4f0303d0-78c2-4634-b7c0-66288019697e
  modified: 2026-12-07T11:45:25.489Z
---

**Builds (2026-12-07), all under /root/swarm_dev:**
- `python3 n200/mk14.py n200/night_src13.py n200/night_src14.py` -> flags SP_N_COVIS, SP_N_REARM (v217).
- `python3 n200/mk15.py n200/night_src14.py n200/night_src15b.py` -> SP_N_TRK=1 joint speed-aware tracker (exact
  assignment by subset DP, 2 ms worst case) + mixed-box hold. v218 = first version, v219 = with mixed hold.
- `python3 n200/mk16.py n200/night_src15b.py n200/night_src16.py` -> extra flags, all off by default (AGREF, ONEM,
  OUT_MID, IN_MID, COUNT: only ONEM is harmless, see [[sentinel-replay-identity-1207]]).
- `python3 n200/mk17.py n200/night_src16.py n200/night_src17.py` -> SP_N_NOWAIT (1 = entry proof only, 2 = any proof):
  a free candidate standing in a group with reported men is reported at once when every reported man of the group is a
  followed (not "again"), sure figure of the same frame and their boxes are >= 6 px apart (proof "+beside").
- Agent dir: `REBUILD=1 python3 n200/build.py vNNN n200/night_srcXX.py v219/loop200.npy v219/model_night200.onnx`, then
  `python3 n200/bake.py vNNN [SP_NAME=VALUE ...]` (bakes SP_DARK_LEVEL 0.0 and SP_N_GATE 0.13 = dark nights only; pass
  SP_N_GATE=0.0 for every night).
- v221 = src16 + bake GATE 0, TRK 1, COVIS 1, REARM 1 (sha 867572e3...; replay 83 missed + 12 FA = 95). Never confirmed.
- **v223 = src17 + the same bake + SP_N_NOWAIT=2** (sha 7c024be54a24...; replay 69 + 11 = 80: dark 31, dim 12, moon 37,
  empties 0; flown versions on the same 882 flights: 140). v222 = same source, replay only.

**Why NOWAIT (found 11:38 UTC 12-07 in the dev logs):** a newcomer followed in from outside who walks beside a reported man
was a free candidate but "waited" up to SP_N_SYNC_WAIT 14 s for a frame a group with a reported man in it can never give,
and was under 20 px by then. Replay: 95 -> 84 (NOWAIT=1) / 80 (NOWAIT=2); flights better 16, worse 3; "+beside" reports
83 valid of 87. ONEM on top: 79 (one flight) - left off.

**Fresh-seed confirmation k223 (started 11:44 UTC 12-07, stage 1 = 1020 flights, ~4.3 h, PGID 3852980):**
plan c40/confirm223.json (replaces confirm221.json, never flown), jobs c40/jobs_k223_s1.txt / _s2.txt, chains
c40/chain_k223_s1.sh / _s2.sh (marker c40/chain_k223_s1.done), results c40/k223_t, c40/k215_t, c40/k223_e, read-out
`python3 dbg/an1207/cmp_k223.py [1|2] [--partial]`. Rule: 420 fresh theft nights (v223 and v215 on the same seeds) + 180
empty nights (v223); SHIP if paired z <= -2.18 at stage 1 (or on all 700 after stage 2 = 280 more), <= 2 false alarms on
the empties, every flight lands, timing check (dbg/time_agent.py on pinned cores, quiet machine: worst 5-act window under the 500 ms budget, 0 strikes; v213 was 230-255 ms, v100 152-155); STOP if the stage 1 difference is >= 0.
Prediction from the replay (optimistic): v215 72.6 night mistakes per 400 theft nights -> v223 41.7 (-0.077 per seed).
If SHIP: package v223 (`swarm model package ... --output`, verify), replace /root/swarm/Submission/submission.zip, keep a
copy in /root/submission_review. Local only: on-chain needs a new hotkey and the user's explicit request.

**Day identity check PASSED 12:49 UTC 12-07** (c40/k223_day = c40/h3_v215day on all 6 day seeds).

**Prepared for the swap (12:10 UTC 12-07):** package already built and verified at /root/submission_review/submission_v223.zip
(sha 72137f4dc2b7..., 44,441,743 bytes, source pkg/v223; `swarm model verify`: compliant, runtime smoke ok). The live zip is
still v215 (sha 84a09ca475db...). Checks still owed before copying it to /root/swarm/Submission/submission.zip, besides the
ship rule: (1) day identity - c40/k223_day (v223 on the 6 day seeds of c40/confirm215.json) must give the same verdicts as
c40/h3_v215day; (2) timing on the quiet machine (dbg/time_agent.py); (3) a few flights from the unpacked zip identical to
the test flights. Instrumented coverage flights: c40/cov223 (*_cov.npz, read with dbg/an1207/cov_cells.py).

**Coverage cost of the stand-off patrol (measured on logged flights):** it searches 0.990 of the field on empty nights
and 0.967 on theft nights (v100: 1.000) -> -0.009 seed score per empty night, -0.007 per theft night. On every night
that is about -0.0033 of final score against v215 (1.3 mistakes' worth). Not yet fixed (idea: cover the missing cells
before docking).

**Dev flights d218 (v218 flags, h1 seeds):** stopped at 11:24 UTC after ~260 of 610 flights (dev only; replay agreed:
overall new - before -0.043 +- 0.028 per seed at 164 seeds). `python3 dbg/an1207/cmp_d218.py`.
Do not run the replay with many processes while flights run (8 is fine).

**Day test (not my part, user 2026-12-07: another person does the day part):** d171 on 150 day dev seeds gave v100 25 ->
18 mistakes (z -1.0, unproven); dfar_v160 rejected (+10.1 +- 6.2 per 2000). Hand over, do no further day work.
See [[sentinel-scope-night-only]], [[sentinel-submissions]].

**Mop-up arm (built 12:57 UTC 12-07, not a candidate yet):** `python3 n200/mk20.py n200/night_src17.py n200/night_src20.py`
adds SP_N_MOP (agent keeps its own book of searched cells; after a complete loop it looks at the unsearched patches while
time lasts, then goes home with SP_N_MOP_SPARE 6 s extra in hand). v226 = src20 + v223's bake (flag off: same behaviour as
v223), v227 = the same + SP_N_MOP=1. Instrumented test flights: c40/cov227 (the 5 seeds of c40/cov223) and c40/cov227b (8
theft dev seeds whose logged coverage was 0.66-0.90), read with `python3 dbg/an1207/cov_check.py c40/cov227 c40/cov227b`.
Why: 12 % of logged theft nights have coverage under 0.90 (mean 0.83) and make 60 % of the theft-night coverage loss;
empties lose ~1 %. Whole arm is worth about +0.003 of final score at most. See [[sentinel-night-leftovers-1207]].

**13:28 UTC 12-07 results:** zip identity PASS (c40/zip223: 2 day + 2 night theft seeds flown from the unpacked
/root/submission_review/submission_v223.zip = the tested directory, verdicts, score, coverage; all 11 agent files byte-identical).
So for a swap only the ship rule and the timing check on the quiet machine are still owed.
v227 mop-up, first try (13 flights): the agent's cell book is right (0-6 cells called searched that are not, per flight; it
errs on the unsearched side by 15-112 cells) but the mop-up ran in 2 of 13 flights only (+0.047 and +0.007 coverage): the
loop's time-home estimate (33-36 s beside the dock) left no room. Logged flights (882): time home = 11 + 0.32 s per metre
from the dock, at most 7 s over; from within 30 m 18-24 s; landing at 352 s median, 380 s latest.
v228 = `python3 n200/mk21.py n200/night_src20.py n200/night_src21.py` (mop-up's own time home 25 + 0.34 d where the line to
the dock is clear, viewing points within 48 m of the dock) + the same bake + SP_N_MOP=1; test flights c40/cov228 (same 13
seeds, started 13:30 UTC), read with dbg/an1207/cov_check.py. Low-coverage theft nights (0.66-0.90) are mostly the far
south-west lobe left unflown when the loop starts from a far station: the mop-up near the dock does not reach that.

**v228 mop-up re-test (13:57 UTC 12-07, c40/cov228, 13 dev flights):** it ran in 7 flights; where it ran coverage rose
+0.004..+0.103 (empties 0.9938 -> 0.9981 and 0.9804 -> 0.9975; theft 0.9875 -> 0.9997, 0.9882 -> 0.9997, 0.888 -> 0.991);
verdicts unchanged in all 13; landings 354-371 s where it ran. It does not run when the loop was cut by time (6 flights)
and does not reach the far south-west lobe. Worth about +0.002-0.003 of final score.
**Check for adding it (written 14:00 UTC, before any flight):** plan c40/confirm228.json, jobs c40/jobs_k228.txt (v228 on 90
empty + 90 theft stage-1 seeds of confirm223 -> c40/k228_e, c40/k228_t), read `python3 dbg/an1207/cmp_k228.py`. Rule: all
land by 382 s, no more mistakes than v223 on the same seeds and no more false alarms on empties, coverage +0.003 on
empties and not lower on theft nights, timing check. Run it ONLY after v223 has passed its own rule and its flights are
complete: `setsid nohup sh c40/run_c202m.sh c40/jobs_k228.txt 88 > c40/chain_k228.log 2>&1 &` (~45 min).

**Two sessions (14:48 UTC 12-07):** a second copy of this conversation (workspace-ea, resumed 14:45) runs beside
workspace-38. Before ANY action on the k223 result (read-out, stage 2, timing, zip swap, k228 flights) check the atomic lock
/root/swarm_dev/c40/k223_actor.lock (owner file) and the log /root/swarm_dev/c40/k223_actions.log; only the lock owner acts.

**STAGE 1 RESULT (15:37 UTC 12-07, c40/k223_readout_s1.txt):** 420 fresh theft nights: v215 45 missed + 14 FA = 59, v223 35 + 10
= 45; difference -0.0333 +- 0.0243 per theft seed, z -1.37 (bound -2.18) -> NOT decisive, stage 2 by the rule. Empties: 0 FA on
180, all landed. Per 2000 seeds -13.3 mistakes (~+0.033 score; minus ~0.003 coverage) - well under the replay prediction (-31).
By group: crew of 1 26 -> 6 (z -3.6); crew of 2 8 -> 8; crews of 3+ 25 -> 31 (worse, noise); dark 9 -> 3, dim/moonlit 50 -> 42.
Timing check c40/time223.sh run on the quiet machine at 15:38 (results c40/time223/*.json); stage 2 chained to start after it
(c40/after_time_s2.sh -> c40/chain_k223_s2.sh, 560 flights, marker c40/chain_k223_s2.done, read `cmp_k223.py 2`, ~18:15 UTC).

**Timing check (15:38-16:05 UTC 12-07, c40/time223 + c40/time223b):** PASS. Speed factor of this machine 0.88 (not 0.50); at
owner-equivalent scale (x1.14) + 10 ms per decision margin: v223 worst window 436-448 ms, v228 476-481 ms, v215 376-433, v100
218-316; 0 strikes for all. Stage 2 flights were paused (SIGSTOP) 15:47-16:05 for the clean measurement and resumed.

**FINAL (stage 2 complete 18:01 UTC 12-07, c40/k223_readout_s2.txt): v223 SHIPPED to the local zip at 18:02 UTC.**
All 700 fresh theft nights: v215 79 missed + 31 FA = 110 -> v223 44 + 14 = 58; -0.0743 +- 0.0184 per seed, z -4.03.
Empties 0 FA/180, all 1060 landed. Crew 1: 49 -> 6 (z -5.9); crew 2: 21 -> 14; crews 3+: 40 -> 38 (no gain: bunched men
are the leftover). Dark 18 -> 9, dim/moonlit 92 -> 49. Per 2000 pooled: -29.7 mistakes, ~+0.074 score.
CAVEAT: the two stages disagree (stage 1 -0.033 +- 0.024 per seed, stage 2 alone -0.136 +- 0.028, gap z ~2.8; the
SIGSTOP pause is not the cause: paused-window flights 6 vs 5 mistakes, and collect202 enforces no timing). Honest range of
the gain: +0.03 to +0.07 score. The pooled 0.074 is the upper end. The act_ms max 1051363 in the read-out = the pause.
Next: k228 mop-up check launched 18:02 (c40/jobs_k228.txt, marker c40/jobs_k228.txt.done, read-out dbg/an1207/cmp_k228.py).

**Direct v100 comparison (2026-12-08 01:56 UTC):** v100p flown on the 152 dark seeds of the 700 (c40/k100_t); dim/moonlit
v100 = v215's legacy-path flights. `python3 dbg/an1207/cmp_v100_night.py`: v100 146 (114 missed + 32 FA) -> v223 58,
z -5.79; dark 54 -> 9, dim/moonlit 92 -> 49; crew 1 59 -> 6, crew 2 42 -> 14, crews 3+ 45 -> 38. Per 2000 (400 theft
nights; empty nights 0 FA for both): v100 83.4 -> 33.1 night mistakes. By stage: stage 1 79 -> 43, stage 2 90 -> 19 per
2000. Expected server score v228 ~0.67-0.70 (official v100 0.578 + 0.0025 x cut 36-50). v100 night ~84 per 2000 matches
the earlier official split estimate. Learned P(new) model variants tau 0.85: also worse (79 vs 62, 103 vs 80); idea closed.

**Caveat found 2026-12-08 (viz flights c40/viz100n):** v215's legacy-mode night flights (k215_t on dim/moonlit nights) are
NOT flight-identical to v100p: the stand-off patrol's start check delays the lane patrol by 1-2 s before the hand-back.
On 2 seeds flown both ways the verdicts agreed (0/1 and 3/3) but report times moved 3-4 s and the lone thief heard the
drone at 139 s in one flight and 191 s in the other. So "dim/moonlit v100 = v215's legacy flights" holds as a statistical
stand-in only, never seed by seed. See [[sentinel-moving-line-visuals]].
