---
name: machine-migration-2026-12-02
description: "2026-12-02 move to a new Vast box: old /root/swarm* paths are symlinks into /workspace; fixes needed after the copy; new hardware limits; /workspace is NOT a volume"
metadata:
  node_type: memory
  type: project
  originSessionId: 744727d2-6cd3-4ff2-b757-b358276d31e1
  modified: 2026-12-02T12:43:40.296Z
---

On 2026-12-02 the old GPU box expired; the user copied everything into /workspace of a new Vast instance (swarm, swarm_dev, submission_review, .claude, .cache).

- All scripts hardcode /root/swarm, /root/swarm_dev, /root/submission_review: these are now symlinks to /workspace/... (also /root/.cache/swarm -> /workspace/.cache/swarm). Symlinks live in the container fs: recreate them after a recycle.
- The copy dropped absolute symlinks: /root/swarm/miner_env/bin/python had to be re-linked to /.uv/python_install/cpython-3.11-linux-x86_64-gnu/bin/python3.11. If a venv command fails with "No such file", check for broken links (find ... -xtype l).
- New hardware: 192 cores (Xeon E7-8890 v4, Broadwell, AVX2 only), 503 GB RAM, RTX 3060 12 GB (torch 2.10 cu128 works). The old box was 128 cores / 251 GB / RTX A2000, so the "72 sims" limit in [[sentinel-standoff-plan]] is now roughly 100+.
- `vast-capabilities` says workspace_is_volume = false: nothing survives a recycle/destroy. Back up the submission zip and key models off-box.
- Old transcripts: /workspace/.claude/projects/-root-swarm (also copied to /root/.claude/projects/-root-swarm for /resume). Main session 6902d36f.

**Why:** the work continues from where the old session stopped (v107/v108 eval runs interrupted mid-way, submission = v100).
**How to apply:** before comparing new runs against old-machine runs (c40/a100, n104, ...), confirm that re-running a few seeds gives identical reads here; if not, re-run both arms on this machine.

**CPU quota (found 2026-12-03):** the container is capped at 92.16 CPUs (/sys/fs/cgroup/cpu/cpu.cfs_quota_us = 9216000
per 100000) although 192 threads are visible. Sim throughput is ~290 sims/hour whatever the parallelism: run <= 95 sims
at once (150 parallel only made each sim proportionally slower).

**Memory cap (found 2026-12-03 18:40 UTC):** the container's cgroup memory limit is 342 GB (not the 503 GB `free` shows;
/sys/fs/cgroup/memory/memory.limit_in_bytes). Sims with the funnel loggers (collect132) hold 2.3-3.5 GB each, so 150 parallel
sims hit the cap and the kernel killed 95 of them silently (memory.oom_control oom_kill 95): the queue runner counts a killed
sim as finished and its seed simply has no JSON. Keep P <= 90 (also the CPU quota, so nothing is lost), and after any
queue check `started - with JSON` in c40/qtimes.log; re-running the same queue redoes the seeds without a JSON.
