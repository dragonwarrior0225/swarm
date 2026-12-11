# Swarm Sentinel miner workspace (backup for moving servers)

Snapshot of the development workspace for the Swarm Sentinel `cf_solar_patrol` drone agent, taken 2026-12-11.
It holds what is needed to keep developing and testing on another server. Training data, the Python environment,
the wallet and credentials are **not** here (see "Not included").

## Layout

| Path | What |
|---|---|
| `swarm_dev/` | Dev workspace: test harness, tools, every agent version (`v*/`, each a complete agent with its networks), flight logs (`c40/`), trained networks (`models/`), seed pool, research notes and reports |
| `swarm_dev/c40/` | Flight logs by test (one JSON per flight), job lists, schedulers (`sched2.py`), readers, pre-registrations (`confirm_*.json`), action log (`k223_actions.log`) |
| `swarm_dev/migrate/` | Package lists of the Python environments, `claude_memory/` (the assistant's project notes) |
| `submission_review/` | Packaged submissions: `submission_v233.zip` (the live local zip), `submission_v100.zip` (on chain), v215 / v223 / v228 (earlier confirmed versions) |
| `sentinel_official/` | Official results of v100 and tools to read them |
| `research_notes/`, `reports/` | Earlier research output kept at workspace level |

## Restore on a new server

The scripts hard-code `/root/swarm`, `/root/swarm_dev` and `/root/submission_review`.

```bash
# 1. this repository
git clone <this repo> /workspace/backup
mv /workspace/backup/swarm_dev /workspace/backup/submission_review /workspace/backup/sentinel_official /workspace/
ln -s /workspace/swarm_dev /root/swarm_dev
ln -s /workspace/submission_review /root/submission_review

# 2. the simulator (upstream, release 6.1.0; 6.2.0 does not change the Sentinel rules)
git clone https://github.com/swarm-subnet/swarm.git /workspace/swarm
git -C /workspace/swarm checkout c5642c23966b77eeab1c869c3dfa4b2ab02157f0
ln -s /workspace/swarm /root/swarm
mkdir -p /root/swarm/Submission
cp /workspace/submission_review/submission_v233.zip /root/swarm/Submission/submission.zip   # the live zip

# 3. the Python environment (3.11; the list installs /root/swarm in editable mode, so step 2 comes first)
uv venv /root/swarm/miner_env --python 3.11
uv pip install --python /root/swarm/miner_env/bin/python -r /root/swarm_dev/migrate/req_miner_env_2026-12-11.txt

# 4. the assistant's notes (open Claude Code in /workspace so they are found)
mkdir -p /root/.claude/projects/-workspace/memory
cp -a /root/swarm_dev/migrate/claude_memory/. /root/.claude/projects/-workspace/memory/

# 5. check: one flight must reproduce the logged result (about 15 minutes)
cd /root/swarm_dev
S=$(ls c40/ce1_v246 | head -1 | sed 's/.json//')
/root/swarm/miner_env/bin/python dbg/collect202.py v246/drone_agent.py $S /tmp/check.json
python3 -c "import json,sys; a=json.load(open('/tmp/check.json')); b=json.load(open('c40/ce1_v246/$S.json')); print('same' if a['verdicts']==b['verdicts'] and a['missed']==b['missed'] else 'DIFFERENT')"
```

Each flight needs about 2.5-3.5 GB of RAM; the old server ran 88 at once on 92 cores
(`python c40/sched2.py JOBS_FILE 88 44` keeps the total under the first number).

## State at the snapshot

- Local live zip: v233. On chain: v100.
- Day candidate v271: stage 1 of the pre-registered test `swarm_dev/c40/confirm_day1210.json` read
  (-5.6 +- 3.3 mistakes per 2000, z -1.73); stage 2 paused at 454 + 453 of 1000 + 1000 flights
  (`c40/ce2_v246`, `c40/ce2_v271`). Resume with `c40/jobs_ce2b.txt` / `c40/jobs_ce2c.txt`, then `python3 c40/read_ce.py 12`.
- Details: `swarm_dev/migrate/claude_memory/sentinel-day-rebuild-1209.md` and the other notes there.

## Not included

| What | Where on the old server | Size | Why |
|---|---|---|---|
| Wallet | `/root/.bittensor` | 80 KB | Keys never go into a repository: move by hand over SSH |
| Credentials, conversation transcripts | `/root/.claude` | 0.7 GB | Private |
| Rendered training frames | `swarm_dev/data/` | 187 GB | Only for retraining networks; can be rendered again |
| Small training sets | `swarm_dev/crops/`, `ref/`, `cls/` | 4.2 GB | Only for retraining |
| Public datasets | `swarm_dev/ext/`, `/workspace/ext_data/` | 21 GB | Can be downloaded again |
| Picture dumps of night flights | `swarm_dev/c40/**/*.shots.npz` | 1.5 GB | Only for the night replay tool |
| Replay tables | five `*.rows.npy` in `swarm_dev/dbg/an1207`, `an1208` | 0.6 GB | Over GitHub's file limit; rebuilt by the replay tool |
| Packaging copies | `swarm_dev/pkg/`, `pkg_check/` | 0.9 GB | Copies of agent versions |
| Python environment | `swarm/miner_env/` | 9.3 GB | Rebuilt in step 3 |
| Simulator repository | `swarm/` | 0.4 GB | Cloned in step 2 |
