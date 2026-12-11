---
name: sentinel-scope-night-only
description: Scope history - 2026-12-07 night only; CHANGED 2026-12-09 - user asked Claude to update the DAY part too (target day < 20 mistakes per 2000, deep research first); replace the zip only with a tested better version
metadata:
  node_type: memory
  type: feedback
  originSessionId: 4f0303d0-78c2-4634-b7c0-66288019697e
  modified: 2026-12-07T08:43:31.202Z
---

On 2026-12-07 the user said (their words): "you have to update only night's abilarity, other man is updating day's
part. So you have to reduce issue of night and improve score." and then "resume above running test, I mean you don't
have to update anymore after testing. after testing, it's result is good than v100, replace it. and then you have to
update night's part."

**Why:** another person is changing the day behaviour of the agent in parallel; two people editing the day part would
collide. The user's target is still an official score > 0.8.

**How to apply:**
- Change only night behaviour (night patrol, night models, night identity). Do not start new day experiments; a day test
  that was already running may be finished and reported, nothing more.
- Keep the night part mergeable onto someone else's day base: the night controller is appended by n200/build.py and the
  legacy controller is only handed control (see [[sentinel-night-rebuild-1206]]); by day the agent must behave exactly as
  the base does.
- Replace /root/swarm/Submission/submission.zip only with a version whose hold-out test is better than v100's
  (my interpretation: pre-registered hold-out, see [[sentinel-eval-bias-lesson]]).
- When the other person's day version arrives: rebuild the night module on their base and test that the two parts do not
  disturb each other.

**UPDATE 2026-12-09 (~16:05 UTC), user's words:** "After finishing above update. Please update day's part. CUrrent
submission get about 55 mistakes on day per 2000 seeds. but such as night, YOu can reduce it to less than 20. FIrst run
deep research and then update day's part."
- So from 2026-12-09 Claude works on the day part as well (after the running night test, v247, is read). Order asked:
  deep research first, then change the day behaviour. Target: day < 20 mistakes per 2000 seeds.
- Still unknown whether the other person has a newer day version: the day base here is the v100 day controller inside
  v233/v246. Ask / check before merging if a newer day base turns up.
- The zip rule stands: replace only with a version that passes a pre-registered fresh-seed test.
