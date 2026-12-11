---
name: sentinel-correct-seeds-and-fa
description: "How validators pick Sentinel seeds (128-bit world seeds + reference-pilot seed check), the honest eval set built from them, and the measured causes of v19's false alarms and misses (2026-11-24)"
metadata:
  node_type: memory
  type: project
  originSessionId: a3f34952-85de-4b75-8014-da5f63732345
  modified: 2026-11-24T05:58:59.995Z
---

Validators fly Sentinel (cf_solar_patrol, secret_worlds=True) on 128-bit HMAC world seeds, each vetted by the reference-pilot seed check (seed_checks.py CHECK_VERSION 16: every thief who entered seen once, pilot landed; failures replaced). Measured 2026-11-24: 99.8% of seeds pass (1537/1540; failures = flight_limit), so "correct seeds" = right population (128-bit, natural mix), not a big filter. One check = ~23 s CPU; verdicts cached in ~/.cache/swarm/seed_checks/<ver>-c16.

Work dirs (all in /root/swarm_dev): seedpool/ (pool.txt 4000 128-bit seeds, profiles.tsv, run_checks.sh, verdicts.py); ev62/ (honest eval: ev340.txt natural mix = 135 theft + 205 empty; ab_theft.txt, ab_empty60.txt; job.sh/queue.sh/summary.py, variants.txt); collect62.py (v19 flies, its own close-ups recorded + collector's thief/dog close-ups, logs agent_reads); train62.py (hard-example mining, ignore half-cut men at crop edges, zoom val scored as the agent decides); reid62.py; zoomgate_eval.py; analyze_reads.py + fit_same.py (fit same-man rule on agent reads).

v19 false-alarm causes (84 old seeds + replays): repeats ~half (lone thieves walk 40-120 m between sightings; the 35 m gate / capped speed disc let them through; re-id thresholds SAME 0.34 / DIFF 1.2-1.35 far too conservative), not_threat (man at the fence, FENCE_SLACK 2 m let reports through at -2..+0.7 m; also blocks his later valid report), zoom-net errors (half-body box IoU<0.5, dog as person, dusk shadows). Misses: ~half of missed men had confident close-ups held by the repeat gate / re-id.

Honest baseline (ev62/ev340, 340 natural-mix vetted seeds): v19 = 0.9137 (theft 0.785, empty 0.998; men 168/222; FA 47 = repeat 26, not_threat 16, no_object 3, wrong_class 2). A/B on ev62/ab195 (135 theft + 60 empty): v20L (new logic, v19 models) +0.047 (se 0.012); v20Z (+ zoom_g0) +0.062 (se 0.014), theft 0.872, men 183/222, FA 16, natural-mix est 0.949 vs 0.911. v20 logic = fitted same-man rule (SAME_W, fit_same.py on ~400 seeds of agent reads, shipped reid_b), report only >=1 m inside fence, night zoom 0.6, disc cap. Final models: zoom_g (train62 from g0, lr 6e-4), thermal_g (same recall, 23% fewer FPs than v19's), reid unchanged. Shipped as /root/swarm_dev/v20 (= v20G): on ab195 misses 37 + FA 17 -> 0.159 mistakes/seed, x5 ~0.15 (v19 0.304/seed -> 0); still far from champion 0.5608 (needs <=0.075/seed). Model swaps (g0->g, thermal_g) moved agent results only within noise; colour_day_g beats v19's day model offline but was never A/B'd.

Remaining v20 mistakes on 135 theft seeds (~54): identity ~23 (12-13 repeats + ~11 crew mates held as "same", consistent across 4-5 looks; not track mixing (2/654) nor two men in one close-up (1.3%) -- re-id limit, night AUC ~0.83), 14 men in wide frames inside but never zoomed (10 at night: only in night colour frames, outside the ~15 m thermal band on 25 m lanes), ~7 close-ups scored 0.45-0.6, 4 deferred at fence never re-looked, 4 shadowed by an earlier invalid report. Untried levers: narrower night lanes (route planned before day/night is known; re-plan after the climb), night zoom 0.55, multi-look identity.

Lessons: a re-id model retrained on the seeds the rule is fitted on looks better but is worse on unseen seeds (fit the rule only on distances from a network that never saw those seeds); warm-started detector fine-tunes at lr 2e-3 spend most steps recovering (use ~6e-4); zoom_f was trained but never shipped in v19 and beats zoom_e on the agent's own close-ups (0 vs 2 day FAs).

**Why:** user asked (2026-11-24) to cut false alarms and raise final score by collecting many correct 6.1 seeds and retraining with a correct algorithm.
**How to apply:** evaluate on ev62 sets, not the old 84-seed set, and judge runs by the x5-rule score / total mistakes, never summary.py's plain mean (see [[sentinel-6-1-rules]]); sim processes use ~1.7 cores and ~2.5-3 GB each, so ~75 in parallel max on this 128-core box.

Related: [[sentinel-dev-pipeline]], [[sentinel-agent-findings]], [[sentinel-6-1-rules]]
