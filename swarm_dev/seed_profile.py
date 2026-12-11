"""Cheap per-seed profile without running the simulator: theft or not, crew size and style, arrival, night.

  python seed_profile.py START COUNT > profiles.tsv
"""
import sys

import numpy as np

sys.path.insert(0, "/root/swarm")
from swarm.challenge_families.solar_patrol import theft, wind  # noqa: E402

start, count = int(sys.argv[1]), int(sys.argv[2])
print("seed\ttheft\tcrew\tstyle\tarrive_s\tnight")
for s in range(start, start + count):
    rng = np.random.default_rng([theft.THEFT_SEED_STREAM, s])
    has = rng.random() < theft.THEFT_SHARE
    crew = int(theft._pick(rng, theft.CREW)) if has else 0
    style = theft.crew_style(s, crew)[0] if crew else "-"
    arr = round(theft.arrival(s), 1) if crew else -1
    print(f"{s}\t{int(has)}\t{crew}\t{style}\t{arr}\t{int(wind.is_night(s))}")
