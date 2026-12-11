"""A patrol's first MAX_DECISIONS decisions with the collect132 logger (quick checks of early events).
  python short_run.py AGENT_PY SEED MAX_DECISIONS OUT_JSON"""
import sys, functools
sys.path.insert(0, "/root/swarm_dev"); sys.path.insert(0, "/root/swarm_dev/dbg")
import harness
import collect132 as M
agent, seed, maxd, out = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
_run = harness.run
harness.run = lambda *a, **k: _run(*a, max_decisions=maxd, **k)
M.main(agent, seed, out)
