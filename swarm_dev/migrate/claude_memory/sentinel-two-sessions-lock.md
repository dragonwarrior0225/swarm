---
name: sentinel-two-sessions-lock
description: "Two Claude sessions resumed the same conversation (4f0303d0) on 2026-12-07; actor lock c40/k223_actor.lock decides which one acts on the v223 test; the other only reads c40/k223_actions.log"
metadata:
  type: project
---

On 2026-12-07 two Claude Code processes ran the same conversation: workspace-38 (process 3937644, resumed 13:11 UTC) and
a second copy (process 4004940, resumed 14:45 UTC). To avoid double launches (stage 2 twice = ~176 sims, past the memory
limit; timing check twice on the same cores = invalid), workspace-38 took the lock directory
/root/swarm_dev/c40/k223_actor.lock (owner file inside) at 14:48:16 UTC.

**Rule:** only the lock owner runs actions for the v223 test (cmp_k223.py read-out, stage 2 launch, c40/time223.sh timing
check, zip swap, k228 mop-up flights) and logs each in /root/swarm_dev/c40/k223_actions.log. Any other session only reads
that log and reports it. The owner releases the lock if the user asks another session to take over; if the owner is no
longer listed by ListAgents, another session may remove the lock and take over.

**How to apply:** before launching flights or swapping the zip, check for c40/*_actor.lock and ListAgents.
