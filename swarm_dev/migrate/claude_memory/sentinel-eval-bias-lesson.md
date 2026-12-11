---
name: sentinel-eval-bias-lesson
description: Why v141 looked like +0.12 x5 and was really worse than v100 - development seeds first in the queue + regression to the mean in v100-stratified tests; rules for any future candidate evaluation
metadata:
  type: feedback
---

On 2026-12-03 I shipped v141 on "night -46 +- 12 mistakes per 2000 (z -3.8)" and had to revert an hour later: on seeds
never used during development the same agent was +11.6 +- 7.3 WORSE than v100 (complete run; +1.8 +- 8.3 over all seeds) (my own finding, no user correction yet).

**Why:** three errors stacked.
1. Queue order: each new night queue put the seeds an earlier candidate had finished FIRST (x135n = v133-done first; x140a =
   v133-finished first inside each stratum). Those ~200 seeds were exactly the ones whose failures I had read to write the
   v135-v140 rules, so every interim estimate was read on development seeds (clean-stratum rate 0.05/seed there vs 0.21 unseen).
2. Regression to the mean: with strata defined by v100's own result, ANY agent with a different trajectory gains a lot on
   v100's mistake seeds and loses on its clean seeds. The mistake stratum is small and fills first, the clean stratum
   (80% of the weight) fills last, so early totals look great.
3. I stopped at the first significant-looking number (z -3.8 at 282 seeds) instead of a fixed, pre-set sample.

**How to apply:**
- Keep a HOLD-OUT list of seeds that no candidate log is ever opened on; decide ship/no-ship only there, with the sample
  size fixed before the run and the queue in random order (shuffle inside each stratum; never "finished ones first").
- Seeds I looked at while writing a rule are development seeds: report their numbers separately, never in the estimate.
- When stratifying by the baseline's result, read the clean stratum first; do not quote a total until every stratum has
  its planned n. Sanity check: a null candidate (e.g. v129, v119) must come out near 0 with the same procedure.
- A paired gain concentrated in "baseline-mistake" seeds with a loss in "baseline-clean" seeds is the signature of a re-roll,
  not of an improvement.
Related: [[sentinel-night-arms-1203]], [[sentinel-standoff-plan]] (ship rule).
