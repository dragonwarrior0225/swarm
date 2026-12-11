# Flight-log findings that the catalogue must be read against (2026-12-07, own measurements)

Source: offline replay of the agent's own who-is-who rules on logged thermal detections of real simulator flights
(dbg/an1207/replay_id.py). Two sets: "fresh" = 880 v223 flights of the confirmation test (700 nights with thieves,
180 empty nights; 1058 men); "dev" = 882 older stand-off flights (1395 men). The replay reproduces the real flight
result in 873 of 880 fresh flights.

## Where the v223 night mistakes are (fresh set, replay: 45 missed + 17 false alarms = 62 on 700 theft nights)
- Per 2000 server seeds (about 400 theft nights, 600 empty nights with 0 false alarms) this is about 33-35 mistakes.
  A target of < 20 per 2000 means <= ~35 on this set, i.e. about 40 % fewer.
- Crews of 3-5 people are 92 of 700 theft nights but make 38 of 58 real-flight mistakes.
- Missed men by main blocker: low detector score 17, track hijacked by an already reported man 10, held back as
  "maybe an already reported man" 8, box too small 5, near the fence 3, re-linked to a reported man 2.
- False alarms: 12 repeats (same man reported twice), 4 "no object" (right man, badly fitted box - and that man is then
  never reported: one bad box = 2 mistakes), 1 wrong class.
- 42 of the 45 missed men had at least one frame that passed every picture check (score, size, edge, fence, dog,
  height...) and was stopped only by the identity decision. Median clean frames per missed man is ~20-50.
- Typical hijack: a reported man's detection drops for 1-2 frames, a new man stands beside him, the reported track takes
  the new man's detection. Result: the new man is never reported (miss) and the old man, found again on a new track, is
  often reported a second time (repeat).

## Bounds measured in replay
- Perfect frame-to-frame tracking (truth identities fed to the tracker): fresh 62 -> 51, dev 80 -> 71. A better tracker
  alone is worth at most ~20 of 142 mistakes; the rest is the long-gap question "is this figure, back in view after
  seconds to minutes, a man already reported?".
- With a perfect identity decision almost every missed man would be reported (only ~3 had no clean frame).

## Ideas from the catalogue already tested on the logs
- Birth-versus-continuation joining (a figure joins a track only when bonus - cost > 0; standard MHT/PMBM birth logic):
  best setting 142 -> 137 (noise). Stricter joining for reported men's tracks: 142 -> 172 (repeats up).
- Stricter low-score report rule (to stop badly fitted boxes): -4..+2 (noise).
- Height as identity cue: men in one crew differ by 0.13 m median (IQR of one man's per-frame estimate 0.16 m): a weak
  tie-breaker, as the motion/identity researcher found in the literature.
- Learned P(candidate is a not-yet-reported man) (gradient-boosted trees on 34 agent-state features: distances/times to
  reported men's last places, counts of figures and reported men in view, men seen entering vs reported, track history,
  height), trained on one set and tested on the other: AUC 0.90 overall but only 0.71 on the "held" candidates, where
  its confident picks are new men only 32-48 % of the time (coin flip; a miss and a false alarm cost the same, so
  this is no gain). On "mixed box" and "crowded" candidates it is 94-100 % right at P > 0.5 (small numbers).
- Public data: no public thermal, oblique, low-altitude drone dataset with person identities exists (dataset
  researcher); the simulator's own logs (truth identities on every frame) are the best identity training data.
