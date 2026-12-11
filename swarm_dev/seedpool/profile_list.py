"""Profile every seed in a file (one a line) without running the simulator: theft, crew, style, arrival, night."""
import sys
import numpy as np
sys.path.insert(0, "/root/swarm")
from swarm.challenge_families.solar_patrol import theft, wind  # noqa: E402
print("seed\ttheft\tcrew\tstyle\tarrive_s\tnight")
for line in open(sys.argv[1]):
    if not line.strip():
        continue
    s = int(line)
    rng = np.random.default_rng([theft.THEFT_SEED_STREAM, s])
    has = rng.random() < theft.THEFT_SHARE
    crew = int(theft._pick(rng, theft.CREW)) if has else 0
    style = theft.crew_style(s, crew)[0] if crew else "-"
    arr = round(theft.arrival(s), 1) if crew else -1
    print(f"{s}\t{int(has)}\t{crew}\t{style}\t{arr}\t{int(wind.is_night(s))}")
