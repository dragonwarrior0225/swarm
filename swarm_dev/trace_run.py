import sys, json
sys.argv
from harness import run
tr=[]
r=run(sys.argv[1], int(sys.argv[2]), trace=tr)
print({k:r[k] for k in ("coverage","max_h","score")})
fl=[t for t in tr if t[1]==2 and t[2] is not None]
top=sorted(fl, key=lambda t:-t[2])[:8]
for t in top: print(t)
print("first flying:", fl[:6])
