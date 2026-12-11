"""Fly one agent on one official Sentinel world and save the judged result (dev only).

The world seed comes from epoch27_worlds_with_v100_official.json (derived from the published epoch key, exactly as the
validators build it). Usage:
    python fly_official.py AGENT_PY INDEX OUT_JSON [WORLDS_JSON]
"""
import json
import sys
import time

sys.path.insert(0, "/root/swarm_dev")
import harness  # noqa: E402

KEEP = ("night", "threats", "valid", "false_alarms", "missed", "score", "end", "landed", "coverage", "max_h",
        "act_ms_p99", "act_ms_max")


def main(agent_py, index, out_path, worlds_path="/workspace/sentinel_official/epoch27_worlds_with_v100_official.json"):
    rows = json.load(open(worlds_path))["rows"]
    row = rows[int(index)]
    t0 = time.time()
    res = harness.run(agent_py, int(row["world_seed"]))
    out = {k: res.get(k) for k in KEEP}
    out["verdicts"] = [v[3] for v in res.get("verdicts", [])]
    out.update(index=int(index), world_seed=row["world_seed"], official_v100_missed=row["v100_missed"],
               official_v100_fa=row["v100_fa"], official_v100_score=row["v100_score"], wall_s=round(time.time() - t0, 1))
    with open(out_path, "w") as fh:
        json.dump(out, fh, default=str)
    print(json.dumps(out, default=str))


if __name__ == "__main__":
    main(*sys.argv[1:])
