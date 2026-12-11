---
name: sentinel-dev-pipeline
description: "Where the Sentinel (cf_solar_patrol) miner dev workspace, data, models and eval tooling live on this server, and how to run them"
metadata:
  node_type: memory
  type: project
  originSessionId: 60a8e3a6-d0fc-4865-8887-5a99469d1852
  modified: 2026-11-23T19:07:25.622Z
---

The user mines Swarm subnet 124, Sentinel family (cf_solar_patrol). Their submitted agent is v12 (lane sweep + 3 small CenterNet ONNX detectors: model_day / model_night / model_zoom). Simulator here is swarm 6.1.0 at /root/swarm (main), env /root/swarm/miner_env.

- Dev workspace: /root/swarm_dev (harness.py, collect61.py, det.py, train_gpu.py, agents v12..v15 as vNN/drone_agent.py + onnx)
- Collect: `AGENT=vNN/drone_agent.py sh collect_queue.sh SEEDFILE DATASET P` -> data/DATASET/seed_*.pkl.gz (~80 MB each), logs/collect_DATASET.jsonl
- seed_profile.py START COUNT: crew size / style / arrival / night per seed without running the sim (verified exact on 600 seeds) — use it to pick crew-heavy seed lists
- Train: train_gpu.py --mode wide|zoom (GPU RTX A2000), checkpoints in models/NAME/{best.pt,model.onnx}
- Eval: /root/submission_review/evals/run_agent.sh ABS_AGENT_PY OUT SEED over all_seeds.txt (84 seeds: val36+crew+new48); compare.py A B; env vars SP_* toggle agent options
- Baseline v12 on 6.1: 0.8801 on the 84 seeds; all loss is detection (crews at night worst; 35 m repeat gate blocks teammates; repeats of lone thieves who walk >35 m)

Related: [[sentinel-6-1-rules]]
