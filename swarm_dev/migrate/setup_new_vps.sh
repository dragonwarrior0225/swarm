#!/usr/bin/env bash
# Rebuild the Sentinel miner dev workspace on a new Ubuntu 22.04+ server from the Drive backup.
#
#   bash setup_new_vps.sh /path/to/swarm_backup_2026-11-23
#
# Result (same paths as the old server, so every run_*.sh works unchanged):
#   /root/swarm          swarm repo at main b0cc5dd3 (6.0 simulator) + my_agent_v5/v10/v12 + Submission/
#   /root/swarm61        git worktree at PR #248 dcfece27 (6.1 simulator)
#   /root/swarm_dev      dev workspace (harness, eval/train scripts, agents v8-v13, models, seed lists, logs)
#   /root/swarm/miner_env, /root/swarm61_env   Python 3.11 envs with the exact package versions of the old server
# Last step replays seed 50007 with v12 (~7 min) and compares it with the old server's result.
# Safe to re-run. SKIP_CHECK=1 skips the replay.
set -euo pipefail

BACKUP=$(cd "${1:?usage: bash setup_new_vps.sh /path/to/swarm_backup_2026-11-23}" && pwd)
MAIN_COMMIT=b0cc5dd3ff7d680388a4580386535a118095bbb8
PR248_COMMIT=dcfece2742ae07daee5f0fde4234459f70633ad8
REPO_URL=https://github.com/swarm-subnet/swarm.git
TORCH_INDEX=https://download.pytorch.org/whl/cpu

step() { printf '\n=== %s\n' "$*"; }
die() { echo "ERROR: $*" >&2; exit 1; }

for d in my_agent_v12 Submission swarm_dev/migrate/req_swarm61_env.txt swarm_dev/migrate/req_miner_env.txt; do
  [ -e "$BACKUP/$d" ] || die "$BACKUP/$d not found - pass the swarm_backup_2026-11-23 folder"
done

step "1/6 system packages"
glibc=$(ldd --version | head -1 | grep -oE '[0-9]+\.[0-9]+$')
[ "$(printf '%s\n2.34\n' "$glibc" | sort -V | head -1)" = "2.34" ] \
  || die "glibc $glibc is too old for the simulator wheel (needs 2.34+): use Ubuntu 22.04 or newer"
SUDO=""; [ "$(id -u)" -ne 0 ] && SUDO=sudo
export DEBIAN_FRONTEND=noninteractive
$SUDO apt-get update -qq
$SUDO apt-get install -y -qq git curl rsync ca-certificates build-essential >/dev/null
echo "ok (glibc $glibc)"

step "2/6 uv"
export PATH="$HOME/.local/bin:$PATH"
command -v uv >/dev/null || curl -LsSf https://astral.sh/uv/install.sh | sh
uv --version
uv python install 3.11

step "3/6 swarm repo + 6.1 worktree"
[ -d /root/swarm/.git ] || git clone -q "$REPO_URL" /root/swarm
git -C /root/swarm fetch -q origin main "+refs/pull/248/head:refs/remotes/origin/pr248"
if [ "$(git -C /root/swarm rev-parse HEAD)" != "$MAIN_COMMIT" ]; then
  if git -C /root/swarm diff --quiet && git -C /root/swarm diff --cached --quiet; then
    git -C /root/swarm checkout -q --detach "$MAIN_COMMIT"
  else
    echo "WARNING: /root/swarm has local changes - left as is (expected commit $MAIN_COMMIT)"
  fi
fi
if [ ! -d /root/swarm61 ]; then
  if git -C /root/swarm cat-file -e "$PR248_COMMIT^{commit}" 2>/dev/null; then
    git -C /root/swarm worktree add -q --detach /root/swarm61 "$PR248_COMMIT"
  else
    echo "WARNING: PR #248 commit $PR248_COMMIT is gone; using the PR's current head instead"
    git -C /root/swarm worktree add -q --detach /root/swarm61 origin/pr248
  fi
fi
echo "main:  $(git -C /root/swarm log --oneline -1)"
echo "6.1:   $(git -C /root/swarm61 log --oneline -1)"

step "4/6 copy submission + dev workspace"
for d in my_agent_v5 my_agent_v10 my_agent_v12 Submission; do
  [ -e "$BACKUP/$d" ] && rsync -a "$BACKUP/$d" /root/swarm/
done
mkdir -p /root/swarm_dev
rsync -a "$BACKUP/swarm_dev/" /root/swarm_dev/
mkdir -p /root/swarm_dev/data /root/swarm_dev/logs
if [ -d "$BACKUP/claude_memory" ]; then
  mkdir -p /root/.claude/projects/-root-swarm/memory
  rsync -a "$BACKUP/claude_memory/" /root/.claude/projects/-root-swarm/memory/
  echo "Claude Code memory restored"
fi
echo "submission v12: $(ls /root/swarm/my_agent_v12 | tr '\n' ' ')"

step "5/6 Python environments (exact versions from the old server)"
make_env() {  # make_env ENV_DIR REPO_DIR REQ_FILE
  local env=$1 repo=$2 req=$3
  if ! { [ -x "$env/bin/python" ] && "$env/bin/python" -c 'import sys; sys.exit(sys.version_info[:2] != (3, 11))'; }; then
    [ -e "$env" ] && mv "$env" "$env.old.$(date +%s)"
    uv venv -q --python 3.11 "$env"
  fi
  uv pip install -q --python "$env/bin/python" -r "$req" \
    --extra-index-url "$TORCH_INDEX" --index-strategy unsafe-best-match
  uv pip install -q --python "$env/bin/python" --no-deps -e "$repo"
  (cd /tmp && "$env/bin/python" -W ignore -c 'import swarm, onnxruntime, torch, cv2; print("  ok:", swarm.__file__)')
}
make_env /root/swarm61_env /root/swarm61 /root/swarm_dev/migrate/req_swarm61_env.txt
make_env /root/swarm/miner_env /root/swarm /root/swarm_dev/migrate/req_miner_env.txt

step "6/6 check: replay seed 50007 with v12 on the 6.1 simulator"
if [ "${SKIP_CHECK:-0}" = "1" ]; then
  echo "skipped (SKIP_CHECK=1)"
else
  cd /root/swarm_dev
  rm -f logs/setup_check.jsonl logs/setup_check.jsonl.err
  echo "running (about 7 minutes)..."
  sh run_eval61.sh v12/drone_agent.py 50007 logs/setup_check.jsonl
  [ -s logs/setup_check.jsonl.err ] && cat logs/setup_check.jsonl.err
  /root/swarm61_env/bin/python - <<'EOF'
import json, sys
keys = ("end", "threats", "valid", "false_alarms", "missed", "zooms", "score")
def row(path):
    for line in open(path):
        if line.startswith('{"seed": 50007,'):
            return json.loads(line)
    sys.exit("no result for seed 50007 in " + path)
new, old = row("logs/setup_check.jsonl"), row("logs/e61_v12.jsonl")
for k in keys:
    print("  %-13s old=%-8s new=%-8s %s" % (k, old[k], new[k], "ok" if old[k] == new[k] else "DIFFERENT"))
same = all(old[k] == new[k] for k in keys)
print("CHECK PASSED - same result as the old server" if same else "CHECK DIFFERENT - send this output to Claude")
EOF
fi

cpus=$(nproc); ram_gb=$(awk '/MemTotal/ {print int($2/1048576)}' /proc/meminfo)
par=$(( ram_gb / 4 )); [ $par -gt $(( cpus / 2 )) ] && par=$(( cpus / 2 )); [ $par -lt 1 ] && par=1
cat <<EOF

=== Done. This server: $cpus CPUs, $ram_gb GB RAM -> run about $par evals in parallel (each sim ~3.3 GB RAM).
Examples (from /root/swarm_dev):
  sh run_ab61.sh v12/drone_agent.py val36_seeds.txt logs/e61_v12_new.jsonl $par   # v12 on the 6.1 val set
  sh run_ab61.sh v13/drone_agent.py val36_seeds.txt logs/e61_v13.jsonl $par       # v13 (in progress on the old server)
EOF
