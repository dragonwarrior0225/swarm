import sys, os, glob, secrets
sys.path.insert(0, "/root/swarm")
import numpy as np
from swarm.challenge_families.solar_patrol import theft, wind
used = set()
for f in glob.glob("/root/swarm_dev/c40/*.txt") + glob.glob("/root/swarm_dev/c40/*.tsv") + glob.glob("/root/swarm_dev/*.txt"):
    try:
        for tok in open(f).read().split():
            if tok.isdigit(): used.add(tok)
    except Exception: pass
for d in glob.glob("/root/swarm_dev/c40/*/"):
    for f in os.listdir(d):
        if f.endswith(".json"): used.add(f[:-5])
print("used seeds", len(used))
rows = []; nt = ne = 0
rng = secrets.SystemRandom()
while nt < 500 or ne < 150:
    s = rng.getrandbits(128)
    if str(s) in used: continue
    t = theft.has_theft(s)
    if t and nt >= 500: continue
    if not t and ne >= 150: continue
    crew = 0
    if t:
        r = np.random.default_rng([theft.THEFT_SEED_STREAM, int(s)]); r.random()
        crew = int(theft._pick(r, theft.CREW))
        nt += 1
    else:
        ne += 1
    rows.append((s, int(t), crew, int(wind.is_night(s))))
with open("/root/swarm_dev/c40/fresh6.tsv", "w") as f:
    f.write("seed\ttheft\tcrew\tnight\n")
    for r in rows: f.write("\t".join(map(str, r)) + "\n")
open("/root/swarm_dev/c40/fresh6_theft.txt", "w").write("\n".join(str(r[0]) for r in rows if r[1]) + "\n")
open("/root/swarm_dev/c40/fresh6_empty.txt", "w").write("\n".join(str(r[0]) for r in rows if not r[1]) + "\n")
import collections
print("theft", nt, "empty", ne, "crews", sorted(collections.Counter(r[2] for r in rows if r[1]).items()),
      "night theft", sum(r[3] for r in rows if r[1]), "night empty", sum(r[3] for r in rows if not r[1]))
