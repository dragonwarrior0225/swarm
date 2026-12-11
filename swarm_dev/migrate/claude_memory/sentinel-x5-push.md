---
name: sentinel-x5-push
description: "2026-11-24 push to get Sentinel past 0.6 under the x5 rule — what moved mistakes, what did not, tools built (placement fix, re-id, replay, funnel)"
metadata:
  node_type: memory
  type: project
  originSessionId: a3f34952-85de-4b75-8014-da5f63732345
  modified: 2026-11-24T10:53:24.457Z
---

Goal set by user 2026-11-24: x5-rule score > 0.6, i.e. <= ~0.07 mistakes (misses + FAs) per seed. v20 was 0.159.

What moved mistakes (120 dev seeds funnel/seeds120.txt, paired; v20 75 -> v21 62):
- Placement fix (v21): agent placed men through the box centre on a terrain built from the last 40 s of laser points; the laser reads the first surface at the crosshair once a second and ~30% of readings land on panel tables (site map gives table rects: centre, length, width, heading as compass bearing). New Ground class (4 m grid, all readings, tables/buildings masked, IDW) + feet (box bottom): placement error p90 6.6 -> 2.5 m, >5 m errors 12% -> 2-3%. Big day gain.
- Bigger re-id reid_f (reid63.py, ResNet on 128x64, trained on c61 only so the same-man rule can be fitted cleanly on c62): val AUC day 0.980 / night 0.896 (shipped 0.947/0.826); replay mistakes 229 -> 212.
- Night did not improve with any of these (59 night dev seeds ~32 mistakes for v20/v21/v22); night misses are mostly men never in a close-up (seen only in night colour frames, outside the narrow thermal strip) and crew mates held as same.
- Fence margin 0 m (v22) added not_threat FAs without saving men: keep 1.0 m.

HELD-OUT VERDICT (ev62 ab195, 130 theft seeds, 2026-11-24 09:28): v20G 52 mistakes, v21 59 (+7, se 6), v25 57 (+5, se 7). None of the above transferred; v20 (= v20G) stays the best measured agent (~0.159 mistakes/seed, x5 ~0.15). Dev-set gains (-13 on 120 seeds, single runs) were within noise. Removing the placement bias removed an accidental protection: men just outside the fence now get placed inside (day not_threat 3 -> 6). Night-only re-id and re-id on all seeds did not beat reid_f. Lesson: one run per variant on ~120 seeds has ~+-6 mistakes of noise; compare on >= 400 paired theft seeds before believing a 10% change.

Round 2 (from v20, 2026-11-24 ~10:00): submission zip of v20 built and verified (/root/swarm/Submission/submission.zip; no wallet on this box, user submits elsewhere). Two men seen at once in one wide frame (both score >= 0.6, >= 3 m apart, boxes >= 10 px apart) were two thieves in 237/237 logged pairs -> reliable "different men" evidence, but a man changes tracks, so marks on tracks did nothing (v26 = v20 decision for decision); remembering the two spots (30 s, 3 m) instead fixed the replayed case (v30). Thermal on every night frame (v27) doubled night mistakes (9 -> 17). Crew evidence ("more men seen at once than reported") in the same-man rule: -7% identity read-errors on 359 patrols (small-sample fits had said -35%). Night zoom 0.55 kept.

Tools: replay.py + reads_dump.py (offline decision replay on recorded reads; decision knobs are saturated there), funnel.py (per-man stage where lost, clean runs), collect63.py (log agent reads with truth/embeddings, no frames), placement.py, analyze63.py, ev62/x5.py (x5 scoring of A/B runs). Long JSON lines appended by many processes interleave: write one file per seed.

**Why:** the leaderboard uses the x5 rule (see [[sentinel-6-1-rules]]); champion ~0.56.
**How to apply:** judge every change by misses + FAs on paired seeds; night is the open problem.

Related: [[sentinel-correct-seeds-and-fa]], [[sentinel-dev-pipeline]]
