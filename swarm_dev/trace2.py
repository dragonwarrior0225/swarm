import sys
from harness import run
tr=[]
r=run(sys.argv[1], int(sys.argv[2]), trace=tr)
for t in tr:
    if 160 <= t[0] <= 176: print(t, "ground", round(t[3]-t[2],2))
