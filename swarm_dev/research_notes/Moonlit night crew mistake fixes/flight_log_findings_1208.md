# Own flight-log measurements behind this research round (2026-12-08)

Source: the 700 fresh theft nights + 180 empty nights flown on 2026-12-07 for the v223 confirmation (v223 = v228 for
mistakes), v100 flown on the same seeds (dark nights 2026-12-08), offline replay of the agent's who-is-who rules
(dbg/an1207/replay_id.py), scripts in /root/swarm_dev/dbg/an1208/.

## The real night level, re-weighted to the simulator's crew mix
- The test seeds had too few crews: crew 1/2/3/4/5 = 462/146/69/18/5 of 700 (66 % lone thieves) while the simulator
  draws crews 45/35/13/5/2 %. The validator's seed check drops only ~0.2 % of seeds, so the server sees the simulator mix.
- Re-weighted night mistakes per 2000 seeds (400 theft nights; empty nights add ~0 for both): v100 104.9 +- 9.9 (matches
  the official v100 run, ~100 at night), current agent 51.4 +- 7.1 (the unweighted 33 was biased low). Difference -53.6
  +- 12.5 (the two test halves gave -37 and -82).
- Current agent, mistakes per theft night by crew size: 1: 0.013, 2: 0.096, 3: 0.348, 4: 0.556, 5: 0.80 (v100: 0.128,
  0.288, 0.377, 0.944, 0.40). Share of what is left at the natural mix: lone 5 %, crew 2 26 %, crew 3 35 %, crew 4 22 %,
  crew 5 12 %. The stand-off patrol fixed lone thieves but barely helped crews of 3+.
- Moonlight is not the cause: the per-night rate is 0.089 on dim/moonlit nights and 0.059 on dark nights (difference within
  chance, p ~ 0.1); in the simulator the moon only changes the colour camera. Moonlit nights have more mistakes in total
  because they are 3.6 times as many.
- Target < 20 per 2000 means < 0.05 mistakes per theft night at the natural mix, i.e. crews must improve 2.5-3 times.

## Why crew men are missed (fresh flights, crews of 2+, 42 missed men)
- All missed men were seen before they heard the drone; median 100+ frames each.
- Out of the picture: during the stand-off watch after they came in, missed men were in the thermal picture in 42 % of
  frames (14 % at >= 20 px), against 75 % (49 %) for men who were reported. The camera stays on the hole while the crew
  walks off to the tables; after the hole watch ends the camera turns round (lighthouse) and the loop starts at 228 s.
- Two halves: about 22 missed men were mostly out of view or too small/far (blockers score/small/held); about 20 were in
  view most of the time but their detections were taken by a reported man's track (track hijack after a 1-4 frame gap,
  often while walking in single file or standing within 1-2 m), so they counted as already reported (and the real
  reported man was often reported again = repeat).
- Crew styles (simulator): tight crews of 3+ 0.465 mistakes per night, loose 3+ 0.372, crews of 2 0.07-0.12.
- Box quality is not the limit: man detections with score >= 0.8 at 14-20 px are a man with a good box (IoU >= 0.5)
  97.9-98.6 % of the time (99.3-99.5 % at >= 20 px).
- Earlier replay bounds: perfect frame-to-frame tracking removes ~18 % of night mistakes; a perfect identity decision
  almost all; a learned P(new man) on 34 agent-state features was a coin flip on the hard held-back cases.

## Fix under test (dev, started 03:05 UTC 2026-12-08, 816 flights on 204 fresh crew nights)
"Crew watch": after the first report the camera keeps the whole crew in the picture (figure looked at, unreported figures
near the crew, the hole while watched, reported men, recent last places of reported men, as many as fit in 38 deg);
variant 2 also holds the loop while an unreported man-like figure near the crew was seen in the last 20 s (coverage
is cheap to give up on theft nights: one mistake costs about as much as losing 30 % coverage on 80 nights); variant 3 also
moves the station to 50 m from the crew's middle even within earshot.
