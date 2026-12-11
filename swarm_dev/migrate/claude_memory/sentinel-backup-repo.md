---
name: sentinel-backup-repo
description: 2026-12-11 server-move backup of the Sentinel workspace as a git repository (github dragonwarrior0225/swarm), what is in it, what is left out, how it is pushed and restored
metadata:
  type: reference
---

User asked 2026-12-11 ~12:35 UTC: move the project to another VPS; put the essential files into
https://github.com/dragonwarrior0225/swarm.git (PUBLIC when checked, was empty).

- Local repository: git dir `/workspace/swarm_backup.git`, work tree `/workspace` (so nothing was copied); use
  `git --git-dir=/workspace/swarm_backup.git --work-tree=/workspace ...`. Excludes in its `info/exclude`. NEVER `add -A`
  there (the work tree holds keys and other projects): add explicit paths only.
- Six commits (75,112 files, ~2.5 GB): (1) README.md + swarm_dev without c40/models (tools, all 217 agent versions = only
  0.21 GB unique, dbg, seedpool, notes) + sentinel_official + /workspace/research_notes, reports + zips v100, v215, v223,
  v228, v233; (2-3) swarm_dev/models; (4-6) swarm_dev/c40 logs.
- The assistant's notes go along as `swarm_dev/migrate/claude_memory/` (copy WITHOUT ssh-ip-allowlist.md: it holds IPs).
  Package lists: `swarm_dev/migrate/req_miner_env_2026-12-11.txt`, `req_venv_main_2026-12-11.txt`.
- Left out on purpose: wallet `/root/.bittensor`, credentials and transcripts (`/root/.claude`), swarm_dev/data (187 GB),
  crops/ref/cls, ext + /workspace/ext_data, `*.shots.npz` (1.45 GB, night replay pictures), five `*.rows.npy` > 100 MB,
  pkg/, miner_env, the upstream swarm clone (re-clone at c5642c23). README.md at /workspace lists all this + restore steps.
- Push: GitHub refuses pushes > 2 GB, so `bash /workspace/push_swarm_backup.sh` pushes commit by commit (HTTPS with the
  VS Code sign-in; `... ssh` uses deploy key `~/.ssh/swarm_backup_deploy`, remote `origin-ssh`). This machine has no
  GitHub login: the user pushes, or adds the public key as a deploy key with write access. Told the user the repository
  is public (agent, networks and notes would be readable by competitors) and to make it private first.
- [[machine-migration-2026-12-02]] has the lessons of the previous move (paths, python link, CPU/memory caps).
