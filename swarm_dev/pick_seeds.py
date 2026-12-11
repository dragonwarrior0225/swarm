import sys
sys.path.insert(0, "/root/swarm")
from swarm.challenge_families.solar_patrol.theft import has_theft
start, n_theft, n_empty = map(int, sys.argv[1:4])
th, em, s = [], [], start
while len(th) < n_theft or len(em) < n_empty:
    (th if has_theft(s) else em).append(s) if (len(th) < n_theft if has_theft(s) else len(em) < n_empty) else None
    s += 1
print(" ".join(map(str, th + em)))
