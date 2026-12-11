---
name: sentinel-replay-identity-1207
description: "Offline replay tool for the night who-is-who rules (882 logged flights, 2 s per run), what it showed (identity = half of night mistakes), which rule changes helped and which failed"
metadata:
  node_type: memory
  type: project
  originSessionId: 4f0303d0-78c2-4634-b7c0-66288019697e
  modified: 2026-12-07T11:14:55.167Z
---

**Tool (2026-12-07).** `python3 dbg/an1207/replay_id.py AGENT_DIR "SP_X=1,SP_Y=2" OUT_JSON [dark|dim|moon|empty|all] [PROCS]`
feeds the logged thermal detections of real stand-off flights (c40/h3_v215 dark 180 + h1_v213 dark 150 / dim 110 / moon 350
+ 98 dark empties = 882 flights, 1395 men) through the agent's own `_associate/_ledger/_choose` and judges the reports with
the logged judge boxes. Reproduces the real flight on 870 of 882. `RP_ORACLE=1` = perfect frame-to-frame tracking (only
without SP_N_TRK). `RP_ROWS=1` dumps one row per detection (features + truth) to OUT.rows.npy. Companion:
`dbg/an1207/replay_trace.py AGENT_DIR "FLAGS" DIR SEED [T0 T1]` (frame by frame per man), `dbg/an1207/time_trk.py`.
Limit: the camera path is the logged one, and a new detector cannot be tested (needs real flights).
h1 and h3 seeds are DEV seeds now (tuned on) - see [[sentinel-eval-bias-lesson]].

**Where night men are lost (stand-off patrol, v213/v215 logs: 119 missed + 21 FA = 140):**
- 86 % of men are reported within 30 s of stepping in. First man of a crew never reported 3.8 %, 2nd 10 %, 3rd 29 %,
  4th 35 % -> 101 of 119 misses are non-first men of multi-man crews.
- 76 of the 83 men still missed after the fixes had at least one clean frame with score >= 0.8 while surely inside: they are
  lost to the who-is-who rules, not to the camera. Bound with a PERFECT who-is-who and today's gates: 33 missed + 14 FA = 47.
- Perfect frame-to-frame tracking with today's rules: 81; plus reported men followed 3-30 s through gaps: 69-62.
- By way-in distance from the dock (mistakes per flight): 0-75 m 0.15, 75-150 m 0.08, 150+ m 0.50 (24 flights, hole seen
  late or never). No single cause found for the near ones.
- The agent's middle estimate of inside/outside (`inb`) is exact to ~0.5 m (98 % of figures put 0.5 m outside are outside).

**Rule changes, replay mistakes on the 882 flights (baseline 140):**
- HELPED: SP_N_COVIS=1 (figure seen beside a followed reported man is not him) + SP_N_REARM=1 -> 113; plus the joint,
  speed-aware tracker SP_N_TRK=1 -> 97; plus credible "mixed box" hold (v219) -> 95. Per class dark 62 -> 39,
  dim 19 -> 14, moon 59 -> 42, empties 0 FA. SP_N_ONEM=1 (reported man's figure counts whatever its height) -> 94 (noise).
- FAILED (do not retry without new information): ledger refresh on "again" links SP_N_AGREF (-7 misses, +12 repeats; the
  "again" rule links the wrong man 8 % of the time, 22 % for tracks born < 5 m from the fence); COVIS=2; outside/inside by
  the middle estimate SP_N_OUT_MID / SP_N_IN_MID (repeats double: men who turn back to widen the hole, crowd at the hole);
  smaller boxes SP_N_MIN_PX 17/14/12 and lower SP_N_TALL (unlocked men are then held by identity, repeats grow); counting
  pick SP_N_COUNT (right only half the time); longer chains for reported men with the real tracker (neutral); sync wait /
  group size (current values are the optimum); relaxing SP_N_REP.
- Reports are 99 % valid for every proof (apart 601/607, entry 439/443, together 272/274); the next-best candidates are
  about 40-50 % new, so lowering the bar does not pay (a miss and a false alarm cost the same).

**Later the same day (rules of v223, replay 69 missed + 11 FA = 80; tools dbg/an1207/census.py, miss_story.py, miss_rows.py,
held_story.py, entry_diag.py; replay_id.py takes RP_SET="N_NAME=value" for constants without a flag):**
- Where the 80 are: single thieves 4 (364 flights); crews of 2: 22 (275); crews of 3: 35 (107); 4: 12 (30); 5: 7 (8) ->
  crews of 3+ (18 % of theft nights) make two thirds. Loose crews of 3+ 0.47 per flight, split 0.41, tight 0.26.
  Way-in 25-75 m from the dock 0.13 per flight, 75-150 m 0.06, 150+ m 0.5 (24 flights: the dock lighthouse never sees the
  hole; the station logic `_retreat` only moves once men were found at the fence).
- 97 % of men hear the drone at some time, but 65 % only in the final loop; early hearing is not what loses men.
- A figure the rules hold back ("held") is a reported man in 96.6 % of tracks (1535 of 1589); no simple feature (born at the
  fence, age, size, count of reports) lifts the share of new men above 35 % -> held cannot be relaxed.
- One-frame census (report nobody until one frame shows them all): even with the best frame chosen in hindsight it misses
  81-120 men at today's gates -> worse than the rules.
- FAILED in replay on top of v223 (80): entry gap 2.1 / 2.6 / 3.1 s -> 82 / 81 / 81; "again" rule off or not for fence-born
  tracks -> 80 / 79-80; entry-proof men never wait (NOWAIT=3) -> 88 (repeats 7 -> 14); smaller boxes for entry-proof men
  (17 / 14 px) -> 83; ONEM on top -> 79 (one flight). The rules are at their optimum; what is left needs other information.
- A false report poisons the ledger: one dog reported as a man held back a whole crew of 3 (1 FA + 3 misses).

**Why:** rule tinkering has reached a plateau (91-97); more needs new information (better continuity through the hole, or
a different patrol), not thresholds.
**How to apply:** test any who-is-who idea in the replay first (2 min), then real dev flights, then fresh hold-out seeds.
