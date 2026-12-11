---
name: sentinel-silent-patrol-1204
description: Target is now > 0.97 (champion model 1526 = 10 mistakes / 2000); new "silent" night patrol v200-v204 (thermal lighthouse + one loop, reports on the thermal frame), tools, findings; v151 failed its ship test
metadata:
  type: project
---

**User target (2026-12-04, verbatim sense):** beat the other miners on https://swarm124.com/benchmark?family_id=cf_solar_patrol, i.e. score > 0.97. Their words: "other miners are getting 0.97. You have to win them."

**What 0.97 is:** `benchmark_score` on that page is the same x5-rule score. Champion = model 1526 (0.97276, evaluated 2026-12-04): 2000 seeds, 5 missed, 5 false alarms, 3 timeouts. Public API used (no model downloads): `/api/leaderboard?family_id=cf_solar_patrol`, `/api/benchmark/overview?family_id=...`, `/api/models/{id}/seed-scores?epoch=27`. Ours (v100) makes ~150-170 mistakes per 2000 (x5 ~0.59-0.61): tuning cannot close that; the patrol itself had to change.

**v151 (v100 + dark-night thermal sweep) FAILED its pre-registered ship test** (fresh seeds, complete run 2026-12-04 10:36 UTC): -5.1 +- 3.5 mistakes per 2000 (z -1.45), 5 false alarms on 352 fresh empty flights. Not shipped. Submission stays v100 (sha 4f01f53a...).

**Why v100 loses men (rules, theft.py):** men hear the drone only once inside and while it is airborne, within <= 60 m (3D); 15 % run (half bolt at once and are gone for good), 25 % lie flat. Flying over unreported men is the root loss. Thermal shows a man at 60-110 m, i.e. before he hears. Nobody is inside at t=0 (first men step in after ~15-36 s), all are in by 236 s, one crew and ONE hole per seed (second group of a split crew uses the same hole 30-120 s later), no hole within 30 m of the dock. Every seed has 1-3 dogs inside.

**New night patrol (n200/, agents v200..v204; day still = v151's legacy code):** take off at t=0, "lighthouse" over the dock (turn 45 deg/s, thermal), report each man on the thermal main frame (no close-up), one loop along the fence's 19.5 m inset from 228 s (459 m), land. Geometry probe (c40/probe_loopB, 180 seeds): 96 % of men by day / 90 % by night are shown well before they hear.
- v200 (10 night theft seeds c40/t200a): 13 of 15 men valid but 14 false alarms (13 repeats): tracks by position fail (men walk up to 1.8 m/s for 200 s; dogs/clutter kept old tracks "fresh").
- v202 (n200/night_src3.py): short-lived tracks + a ledger of reported men with honest reach (3 m + 1.9 m/s x time, 6.5 m/s unless followed walking 2 s), "entry proof" (track followed in from outside the fence), stop-and-look at candidates, watch the hole 160 s; standing-height test >= 1.3 m against dogs. Result: 2 FA (was 14), 0 FA on 30 night empties, but 6 of 15 men missed, coverage down (far retreats), 1 timeout.
- v203 (night_src4.py): "station" 63-80 m from the hole instead of far retreats, min box 20 px, count rule (_one_more). v204 (night_src5.py): time-to-home from the ring (return + landing takes 13 s + 0.33 s/m), boxes taller than 2.05 m / wider than 0.95 m not reported (two men in a row -> IoU < 0.5 = "no_object").
- Placement of a thermal detection on the ground: bearing error < 1 m at any range; along the line of sight median 0.5 m, p90 1-2 m.
- Tools: dbg/collect_probe.py + dbg/probe_summ.py (ground-truth geometry), dbg/collect202.py + c40/run_c202.sh (fly an agent with full logs), dbg/n200_summ.py, dbg/n200_why.py (why each false alarm), dbg/names_check.py (undefined names in a built agent), n200/build.py (REBUILD=1 to overwrite). Seeds: c40/t200_night10.txt, c40/t202_night_empty30.txt, c40/probe_seeds.txt.
- Start long runs with `setsid nohup ... &`: runs started inside a tool call die when the turn is interrupted.

Related: [[sentinel-6-1-rules]], [[sentinel-eval-bias-lesson]], [[sentinel-dark-weave-1204]], [[sentinel-standoff-plan]]
