"""Write a confirmation queue on fresh6: python c40/mk_confirm.py OUT_QUEUE AGENT_DIR TAG [AGENT_DIR TAG ...]
Lines interleave the agents seed by seed (theft first, then empties), outputs c40/f6_TAG and c40/f6e_TAG."""
import sys
out, pairs = sys.argv[1], list(zip(sys.argv[2::2], sys.argv[3::2]))
rows = [l.split("\t") for l in open("/root/swarm_dev/c40/fresh6.tsv").read().splitlines()[1:]]
theft = [r[0] for r in rows if r[1] == "1"]; empty = [r[0] for r in rows if r[1] == "0"]
lines = []
for s in theft:
    for a, t in pairs: lines.append(f"{a}/drone_agent.py c40/f6_{t} {s}")
for s in empty:
    for a, t in pairs: lines.append(f"{a}/drone_agent.py c40/f6e_{t} {s}")
open(out, "w").write("\n".join(lines) + "\n"); print(len(lines), "lines")
