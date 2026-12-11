---
name: sentinel-dark-weave-1204
description: 2026-12-04 - thermal identity CLOSED; dark nights located as the night gap; v150/v151 = v100 + dark-night-only thermal sweep: dev dark seeds 93 -> 48 mistakes (arm c); fresh-seed confirmation c40/confirm151.json running; park geometry, garment temperatures, tools dbg/an1204
metadata:
  type: project
---

Continues [[sentinel-thermal-identity-lead]] and [[sentinel-dark-nights]] (same user request: analyse v100, find why it
stalls, ship the best, x5 > 0.8). Submission is still v100.

**Thermal identity: CLOSED, do not retry.** Passive logs of v100 with thermal looks of its own tracks (c40/thl_v100,
collector dbg/collect_thlook.py; stopped at ~630 of 1102 seeds, crews first) on 430 night crew seeds:
- overturning a hold on thermal distance alone: more right holds broken than wrong ones fixed at every threshold
  (e.g. looks to +5 s, >= 2 each: d > 2.0 saves 9 men for 9 repeats); cross-validated +9 per 2000.
- jointly with the colour evidence (p_same band x thermal distance): best cell saves 8-11 men for 4-7 repeats on 430 crew
  seeds = about -2 per 2000. Turning reports into holds: 3 repeats saved for 7 men lost.
- Ceiling by outfits (dbg/an1204/th_ceiling.py + dbg/outfits.py): of 25 day men lost to a wrong hold, only 12 differ from
  the man they were held as in top temperature class (15 with bare/covered face, 20 with hands too).
- Why: the thermal camera sets its own range per frame (coldest point black, hottest white; docs), garments differ by
  1.5-3 C only (tshirt 30, hoodie/hoodie_up 27, work_jacket 25, puffer 23.5; trousers 26.5-27.5; skin 33.5, balaclava 29,
  gloves 28; pack/coil/tools passive), 31% of mates share the top class, and right holds outnumber wrong ones 20-60 : 1.
- By day men are DARK silhouettes in thermal (sunlit ground and 45-65 C glass are hotter); not pursued.

**Where v100's mistakes are (1967 theft seeds, natural mix 147 per 2000):** night crews 82, day crews 41, night lone 16,
day lone 7. Per seed: day lone 0.042, day crew 0.184, night lone 0.092, night crew 0.370 (dbg/an1204/rep_why.py).
Per-man miss rate at night is ~7% for lone thieves and ~9% in crews: detection, not identity, is most of the night loss.
- LONE night thieves missed by moon light: dark 17/93 (18.3%), dim 8/87 (9.2%), moonlit 10/308 (3.2% = the day rate).
- Night close-ups: when a thief is in the 7x frame he is within 50 px of the centre 82-86% of the time on all nights;
  beyond 150 px (outside the 5.7 deg infrared beam) nothing is read on ANY night. 59% of night close-ups show no thief:
  they are false tracks ("nothing labelled" 43%, dogs 17%), never an aim miss (dbg/an1204/beam_aim.py, empty_zoom.py).
- Old screens re-read by moon light (vs e5_v76): v78a (heading weave +-30 deg / 4 s + thermal only) dark 8 -> 5 on 18
  seeds, moonlit 13 -> 22 on 60; v78c (thermal only, no weave) dark 8 -> 9; v74 (2 thermal : 1 colour) dark 20 -> 18 on 41,
  moonlit 30 -> 46 on 168. So more thermal frames alone do nothing; sweeping the thermal frame sideways helps on dark
  nights and anything thermal-heavy hurts on moonlit ones (which is why v78 was dropped when nights were not split).

**Park facts:** ONE fence for every seed (the survey; only tables/trees shift): area 12,843 m2, perimeter 602 m, a
diagonal strip 253 x 78 m. v100's first route = ~8 east-west lanes 25 m apart (40-70 m long); the second pass flies the
SAME lanes back. Thermal frame at -45 deg from 17 m: 10-29 m ahead, +-6.4 m near to +-10.8 m far, so the strips between
lanes get no usable thermal frames on either pass. Coverage score counts thermal frames too (thermal-only flights keep
coverage 0.998-1.0).

**v150 (candidate, /root/swarm_dev/v150, patch dbg/an1204/patch150.py):** v100 + dark-night mode, identical to v100 by
day, on moonlit/dim nights and until the judgement (6 colour frames at patrol height, median brightness < 0.155, at ~18 s).
Dark mode: thermal frames with one colour frame in SP_DARK_RUN+1 (default 3; 0 = thermal only), nose swings
+-SP_DARK_WEAVE (30) deg about the lane every SP_DARK_WEAVE_T (4) s, thermal tilt SP_DARK_TTILT (default -45), frame
heading read from the heading history. Debug runner dbg/an1204/weave_dbg.py AGENT SEED T1.
- Paired test started 2026-12-04 03:04 UTC on ALL dark dev seeds (212 theft + 39 empties, c40/dark_lists.json), random
  order, fixed n, collector collect132.py: arm a (default) -> c40/dk_v150a; arm b (SP_DARK_RUN=0) -> c40/dk_v150b;
  arm c (SP_DARK_RUN=0 SP_DARK_TTILT=-33) -> c40/dk_v150c; identity check c40/id_v150 (14 non-dark seeds must equal v100).
- Value if it works: dark theft seeds are ~76 per 2000 (v100 0.44 mistakes/seed there), so -0.15/seed = -11 per 2000
  (x5 +0.03). A winner must be confirmed on fresh dark seeds (both agents flown) before shipping.

**Dev result (2026-12-04 06:55 UTC, all 212 dark dev theft + 39 empties, plain pairing, v100 93 mistakes):**
arm a (3 thermal : 1 colour, -45) 69 (-24, z -2.5); arm b (thermal only, -45) 62 (-31, z -3.4; 2 dog reports on the 39
empties); arm c (thermal only, thermal tilt -33) 48 (-45, z -4.4; missed 79 -> 36, FA 14 -> 12, empties 0 FA) = -16.3 +- 3.7
per 2000 (x5 +0.04). By cause v100 -> arm c: never zoomed 37 -> 10, not confirmed 17 -> 9, held 15 -> 12, no_object 9 -> 4,
fence 6 -> 2, repeats 5 -> 8. Coverage 1.0, no errors, same act time. Identity check: 13 of 14 non-dark seeds identical to
v100; the 14th has lux 0.0119 and is judged dark by brightness (gate = brightness < 0.155, not lux).
- v151 = v150 with arm c as defaults (SP_DARK_RUN 0, SP_DARK_TTILT -33). Collectors: dbg/collect150.py (= collect132 +
  `dark`, `dark_stats`), dbg/collect150g.py (gate flight: stops once the night is judged, ~1 min).
- Brightness vs lux (fresh empties): lux 0.0033 -> 0.054, 0.0073 -> 0.107, 0.0103 -> 0.149, 0.0116 -> 0.161, 0.016 -> 0.17,
  0.0226 -> 0.24. Share judged dark by lux band (400 gate flights): 0.0111-0.012 65%, -0.013 37%, -0.014 21%, -0.015 8%,
  0.015-0.016 0%. Night shares: lux < 0.0111 20.1%, 0.0111-0.016 9.45%, 0.016-0.0226 10.6%.
- CONFIRMATION on FRESH seeds (plan c40/confirm151.json, pool c40/fresh_dark.json drawn with random.Random(2026120403),
  none ever flown): D = 350 theft (v151 -> c40/fd_v151, v100 -> c40/fd_v100) + 300 empties (v151 only -> c40/fde_v151,
  v100 taken as 0 FA); B = band 0.0111-0.016: 200 + 200 gate flights (c40/gate_v151), full flights only on the 54 theft
  + 52 empty seeds judged dark (c40/fb_v151, fb_v100, fbe_v151). Queues c40/queue_fd151.txt + queue_fb151.txt started
  07:00-07:13 UTC, ~1160 full flights (~4 h). Read with `python dbg/an1204/cmp_fresh.py` (prints only progress until
  complete). Ship rule fixed beforehand: total per 2000 negative at >= 2 sigma and no false-alarm problem on the empties;
  then timing on idle pinned cores, mk_pkg + explicit --output, verify.
- Tools: dbg/an1204/cmp_dark.py CAND_DIR [dark|dim] (dev pairing), cmp_fresh.py, rep_why.py, beam_aim.py,
  empty_zoom.py, conf_by_lux.py (dark-night men never read by the 7x net: 8.5% vs 1% moonlit), repeat_range.py
  (moonlit repeats rise with first-report range: 6% at 55-75 m, 11% beyond 75 m), th_ceiling.py, thl_joint.py.
- Package READY but NOT live (07:30 UTC): pkg/v151 (mk_pkg) -> /root/submission_review/submission_v151.zip (sha 45bbce53...,
  36.36 MB, `swarm model verify` compliant, smoke ok). Timing side by side on 3 dark seeds, idle pinned cores
  (dbg/an1204/timing_dark.sh SEEDS AGENT TAG ...): 0 strikes both, worst window v100 126-241 ms, v151 163-231 ms (budget 500).
  Package reproduction check: c40/pk_v151 (6 fresh seeds via run_queue5, must equal c40/fd_v151).
- Chained after the confirmation (c40/chain_al151.sh): DEV run c40/al_v151 = v151 with SP_DARK_LEVEL=9 (mode on every
  night) on the 221 dim dev theft + 29 empties and 250 moonlit dev theft + 40 empties (plan c40/always151.json); read
  with dbg/an1204/cmp_always.py (by class and by measured brightness). Purpose: where should the brightness gate sit.
- Thermal-frame report ceiling in arm c (dbg/an1204/trep_ceiling.py dk_v150c): boxes >= 0.85: 7468 valid, 46 bad, 399 on
  thieves still outside the fence; empties: 7 truck boxes >= 0.85 in 39 seeds. Missed men with >= 2 plain boxes: not
  confirmed 7/9, never zoomed 2/10, unsure 3/3 -> at most ~5 per 2000 before repeats/trucks. Low priority.
- Not yet done: dim nights (same mode with SP_DARK_LEVEL ~0.25 on the 221 dim dev theft seeds + 29 empties, then fresh
  dim seeds); thermal-frame reports for dark nights (not confirmed 9 + never zoomed 10 remain).

**Other session (workspace-ac) lane split:** it works on bad report boxes / box refiner (ref2/, models/ref_c); it does
not touch v1xx dirs, queues, models/thid_*, Submission. Not user approval for anything.

**How to apply:** ship rule and bias rules as in [[sentinel-standoff-plan]] and [[sentinel-eval-bias-lesson]].
