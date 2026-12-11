---
name: sentinel-crew-mix-bias-1208
description: "2026-12-08: the 700-night k223 test had too few crews (66% lone thieves vs simulator 45%); re-weighted night mistakes per 2000: v100 105, v223/v228 51 (not 33); crews of 2+ = 95% of what is left; always re-weight by crew size"
metadata:
  type: project
---

The fresh seeds left after earlier dev/hold-out draws are skewed to lone thieves: c40/confirm223.json theft nights have
crew 1/2/3/4/5 = 462/146/69/18/5 (66% lone), while theft.py CREW = {1: .45, 2: .35, 3: .13, 4: .05, 5: .02} (the
seedpool/new8000.tsv and new3000.tsv 'crew' column matches the flown threat count and has the natural mix).
Re-weighted by crew size (`python3 dbg/an1208/reweight.py`): night mistakes per 2000 seeds v100 104.9 +- 9.9 (matches the
official ~100 at night), v223/v228 51.4 +- 7.1 (the unweighted 33 was biased low); difference -53.6 +- 12.5 (stage 1
-37, stage 2 -82) -> expected server score ~0.71 (0.67-0.78). Day part = 159 - 105 = ~54.
v223 per theft night by crew: 1: 0.013, 2: 0.096, 3: 0.348, 4: 0.556, 5: 0.8 (v100: 0.128, 0.288, 0.377, 0.944, 0.4);
shares of v223 night mistakes at the natural mix: crew 1 5%, 2 26%, 3 35%, 4 22%, 5 12%. The stand-off patrol fixed lone
thieves but barely helped crews of 3+.
**How to apply:** every future night comparison must be stratified by crew size and re-weighted to CREW (or draw test
seeds by crew strata from the tsv); dev work should target crew nights (seedpool tsv lets you pick them).
See [[sentinel-night-candidate-1207]], [[sentinel-eval-bias-lesson]].
