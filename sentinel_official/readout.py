"""Read out flights on official epoch-27 worlds against v100's official per-seed results (dev only).

    python3 readout.py OUT_DIR [OUT_DIR ...]

For each directory: how many worlds were flown, local missed / false alarms, the same worlds' official v100 numbers,
the paired difference in mistakes, and (only when all 2000 worlds are done) the x5 score computed exactly as the
validators do. For a v100 run, "same as official" counts worlds whose missed and false alarms equal the official ones.
"""
import glob
import json
import math
import os
import sys

WORLDS = "/workspace/sentinel_official/epoch27_worlds_with_v100_official.json"


def x5_score(scores, mistakes):
    ranked = sorted(scores, reverse=True)
    zeroed = 5 * mistakes
    return 0.0 if zeroed >= len(ranked) else sum(ranked[zeroed:]) / len(ranked)


def main(dirs):
    official = {r["index"]: r for r in json.load(open(WORLDS))["rows"]}
    for out_dir in dirs:
        rows = []
        for path in glob.glob(os.path.join(out_dir, "*.json")):
            try:
                rows.append(json.load(open(path)))
            except (OSError, ValueError):
                pass
        if not rows:
            print(f"{out_dir}: no results yet")
            continue
        n = len(rows)
        local_m = sum(r["missed"] for r in rows)
        local_f = sum(r["false_alarms"] for r in rows)
        off_m = sum(official[r["index"]]["v100_missed"] for r in rows)
        off_f = sum(official[r["index"]]["v100_fa"] for r in rows)
        diffs = [(r["missed"] + r["false_alarms"]) - (official[r["index"]]["v100_missed"] + official[r["index"]]["v100_fa"]) for r in rows]
        mean = sum(diffs) / n
        sd = math.sqrt(sum((d - mean) ** 2 for d in diffs) / max(1, n - 1))
        se = sd / math.sqrt(n)
        same = sum(1 for r in rows if (r["missed"], r["false_alarms"]) == (official[r["index"]]["v100_missed"], official[r["index"]]["v100_fa"]))
        nights = sum(1 for r in rows if r.get("night"))
        not_landed = sum(1 for r in rows if not r.get("landed"))
        print(f"{out_dir}: {n} worlds flown ({nights} night), not landed {not_landed}")
        print(f"  local     missed {local_m:4d}  false alarms {local_f:4d}  mistakes {local_m + local_f:4d}")
        print(f"  official  missed {off_m:4d}  false alarms {off_f:4d}  mistakes {off_m + off_f:4d}   (v100, same worlds)")
        print(f"  paired difference: {mean * 2000:+.1f} +- {se * 2000:.1f} mistakes per 2000 worlds (z {mean / se if se > 0 else float('nan'):+.2f});"
              f" worlds identical to v100's official result: {same}/{n}")
        if n == 2000:
            score = x5_score([r["score"] for r in rows], local_m + local_f)
            print(f"  x5 score on all 2000 official worlds: {score:.4f}   (official v100: 0.5784)")


if __name__ == "__main__":
    main(sys.argv[1:] or ["/workspace/sentinel_official/spot_v100"])
