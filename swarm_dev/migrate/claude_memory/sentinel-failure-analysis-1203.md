---
name: sentinel-failure-analysis-1203
description: 2026-12-03 failure analysis of submitted v100 (1722 theft seeds) + verified dead ends + v122 night stand-off linger REJECTED (+4, repeats up)
metadata:
  node_type: memory
  type: project
  originSessionId: 4f0303d0-78c2-4634-b7c0-66288019697e
  modified: 2026-12-03T03:05:51.523Z
---

User asked (2026-12-03): analyze failed seeds of the current submission (v100), find a method, update.

**Where v100's 336 mistakes are (a100 + f5_v100, 1722 theft seeds; scratchpad scripts an/mass.py etc. were throwaway):**
night 231 vs day 105. Weighted mistakes/theft seed 0.194: night crew-2 alone 0.0555 (29%). Causes: night never zoomed 78
(heard before seen: missed 25% vs 4% when seen first, h5_v100), wrong identity holds 67 missed men (34 day / 33 night;
62 of them had a p>=0.6 close-up), repeats 49 FA (37 night), night "no good inside close-up" 34, fence/deferred/partial/unsure
~34, no_object 28, wrong_class 7. Track swaps explain only 9 misses. Every missed man was inside at some point.

**Verified dead ends (offline counterfactuals on logged reads, do not retry):**
- look-distance veto on 'look' holds: right holds dominate every cut (dmin>1.0: 48 right vs 11 wrong-missed).
- re-check held tracks with later gather looks (gather_d): mates look close to the man they are held as (median 0.15 day).
- far-night zoom threshold 0.45 at >=35 m: rescues 7 missed men vs 33 new false-alarm-risk tracks (1016 night seeds).
- therm_w25 (wide thermal): 3.6x cost of thermal_h, and thermal_h already has most of its far recall.
- Night zoom net recall falls with range (95% <30 m, 83-86% 45-60, ~60% 75+; day 90-98% at all ranges); zoom_n/zoom_w2
  were tried before without patrol gain.

**v119 (night tilt -33 + far defer + thermal_h) on 570 common night seeds vs v100:** -8 mistakes (se ~12) = noise.
never zoomed 47 -> 24 but not confirmed 13 -> 22, unsure 5 -> 8; per man +49 found / -42 lost (chaotic churn).
v121 == v119 (216 seeds) and was dropped from the queue before this session.

**v122 = v100 + night linger stand-off 36 m (SP_NLINGER_R, falls back to 16 m), day identical to v100.** Why: h5_v100
heard-first men who first heard it <=45 s after a mate's report: 16 (6 missed), drone 9-16 m off the reported man; a 40 m
stand-off puts 9/16 beyond their own reach (4/16 now). Linger itself helped day and night (v89a vs v82b night -9, day -10).
Queue: c40/queue_r.txt (run_queue4.sh, 1102 night seeds -> c40/a122n, f5_v122n, f6_v122), alongside c40/queue_q.txt
(v119 rest + f6_v100 baseline). Compare: python3 c40/cmp_night.py night f5_v100 f5_v122n (and f6_v100 f6_v122, a100 a122n).

**v122 at 507 night seeds (12-03):** f5 +2, f6 +7, a100 -10 => -1 total (noise). held 24->15, never zoomed 46->41,
but repeats 21->29 (many with no linger close-up before the repeat). Expected effect was tiny (~5 men/1700 seeds) so it
cannot be shown with affordable evals.
**v122 FINAL (1057 night seeds): REJECTED, +4 mistakes (f5 +0, f6 +13, a100 -9); missed 197->185 but repeats 44->59.**
Cause: the 36 m stand-off halves the linger close-ups added to the reported man's identity file (1.9 -> 0.9 per report),
so his later sightings fail to match. Submission stays v100. Untested hybrid: gather close-ups at 16 m, then back off.
- Not a fix: reporter tracks re-identified after a covis reopen (PAIR) -> "out of reach" new man: 26 were truly another
  man (valid finds after a track swap) vs 5 repeats (an/repre.py). Keep PAIR reopen of reporters.
- Not a fix: fly higher at night to shrink hearing radius: coverage counts only frames <=20 m above ground (v99 dead end).

Related: [[sentinel-standoff-plan]], [[sentinel-6-1-rules]]
