---
name: sentinel-entry-counting-1208
description: "User 2026-12-08 13:40 UTC: night target < 10 mistakes per 2000 (from v233 ~42); lead = count men through the hole and report each new entrant (49 of 75 missed crew men seen well while coming in); 4th research round 'Gate entry counting for night crews'"
metadata:
  type: project
---

User 2026-12-08 ~13:40 UTC: reduce night mistakes from ~42 (v233) to < 10 per 2000 seeds; do deeper research on data and
papers and update the night part of the submission. (Champion ~10 mistakes day+night together, so < 10 night alone is
at least champion level; say so honestly.)

**Why entry counting (v233 stage-1 flights, crews 2-5, scratchpad entry_seen.py logic: first second a man stands inside =
timeline holds flag; frames within +-3 s; good = det score >= 0.8, IoU >= 0.3 with his label, >= 20 px):**
missed men: entry seen well 49 (19.3 per 2000 re-weighted), entry in picture but weak 12 (4.3), entry not in picture 14
(7.9); reported men: 766 / 118 / 61. Missed well-seen entrants came a median 7 s after the previous man (19 of 45 within
5 s), so the previous (reported) man's track or the "held" rule eats them.
**How to apply:** design an identity-free entry ledger at the hole (count crossings, report each new entrant at the hole),
test first in replay on logged flights (decision-rule change, path unchanged), then flights. Research round 4: notes
/root/swarm_dev/research_notes/Gate entry counting for night crews/, report reports/Gate entry counting for night crews.md.
Parallel line: nearer station v241 (40 m) / v242 (35 m) dev screen, plan c40/dev_near1208.json, chained after stage 2.
**Replay bounds on v233's 500 stage-1 flights (dbg/an1207/replay_id.py set c1208; replay = real 100 raw mistakes,
489/500 identical; re-weight with scratchpad rw.py), per 2000:** v233 43.4 (31.5 missed + 11.9 FA); perfect frame-to-frame
tracking RP_ORACLE=1 26.6; perfect who-is-who RP_IDORACLE=1 (report any unreported threat's det s >= 0.8, >= 20 px, IoU >= 0.5)
6.2 -> the flown VIEWS already allow < 10; the whole gap is the identity/decision layer. 'held' is essential: RP_NOHELD=1
-> 666 (886 repeats). Perfect entry COUNT (RP_COUNTORACLE=1: release held while true entrants > reported) -> 51.2 (missed
13.2 but FA 38.1: releases the wrong figure); with perfect tracking 33.8. So a count must be paired with a rule that picks
WHICH figure is new. 'taken' cases (26): owner in the same picture 25, newcomer-owner median 1.5 m (17 within 3 m) =
pairs walking together. v233 already has an 'entry' proof (track followed from outside, out_n >= 2).
**Held-rule motion model FAILED (14:30 UTC 12-08):** true thief moves (timeline, dbg/an1208/reach_table.json): still when
last seen -> after 60 s median 2.4 m, p99 51 m; walking -> median 29 m, p99 89 m (v233 rule allows 1.9 or 6.5 m/s x gap,
median reach 112 m on held cases). Replay RP_REACH=99.5/99/97.5 (still = trail spread < 3 m over 5 s): 48.6 / 50.1 / 54.8 vs
43.4 (misses unchanged, repeats up); with perfect tracking 26.6 -> 31.9. Explaining men are mostly still walking ('arrival')
and the agent's ledger positions are stale after swaps. Do not retry a reach-only change.
Research round 4 done (4 notes: gate_crossing_counting, track_confirmation_coalescence, sim_trained_decisions,
entrance_counting_datasets); key ideas: birth-at-hole option in joint assignment + 3-5 frame deferral, "exactly one
unreported" rule after merges, confirmation threshold falling to 0.5 as loss nears, replay-DAgger with cost-to-go labels;
no public dataset fits (TIDOS non-commercial; thermal soccer CC BY-SA; Edinburgh forum tracks for gate tests).
**Report done:** /root/swarm_dev/reports/Gate entry counting for night crews.md (central estimate for the full plan ~18
per 2000; < 10 needs every step at its ceiling). **GATE ORACLE (RP_GATEORACLE=1, RP_GATE_W s: each true entrant force-
reported at his first good frame within W s of first standing inside, on top of v233's own rules):** W 5 -> 32.6 (missed
12.0, FA 20.6), W 15 -> 28.8; with perfect tracking 18.6. Extra repeats come mostly within ~4 s of the man's valid report
(agent's own path reports him again via a second track; part artefact of bolting the oracle on). Report's own criterion:
gate oracle near 16 -> < 10 plausible, near 24 -> out of reach without a new idea => < 10 NOT reachable with the gate idea
alone; realistic target after the full build ~18-25.
**Nearer stand FAILED (dev screen read 12-09 01:05):** v241 40 m +16.2 +- 6.2, v242 35 m +6.8 +- 5.9 per 2000 vs v233 on the
204 dev seeds; split crews 6 -> 19/12 (second group hears the drone on the way in). 50 m stays.
**User 2026-12-08 ~14:45 UTC:** aim = beat the top miner (champion model 1526, 0.9777 on 12-08 re-eval = ~5-7 mistakes
day+night per 2000); reduce night mistakes as fast as possible. Docs: 3x/7x zoom + 7x night vision (IR beam 5.7 deg, 100 m),
reports may be on the zoom image (report_image), 80 zooms/patrol; v233's night patrol uses NO zoom. Next lines: integrated
gate/birth-at-hole rules (replay), then night close-ups at the hole / on held figures.
**12-09 01:10 UTC:** new fresh pool seedpool/gen1209/seeds80k.tsv (night crews 1-5: 7285/5558/2106/819/329; the 1208 pool
has only 64 crew-4 / 10 crew-5 night seeds left). Dev set c40/dev1209.json (580 crew-heavy night theft seeds) flown by v233
-> c40/d9_v233 (replay dev data; c1208 stage-1/2 flights = replay test data). Seeds added to c40/used_seeds_1208.json.
See [[sentinel-crew-identity-1208]], [[sentinel-night-research2-1207]].
