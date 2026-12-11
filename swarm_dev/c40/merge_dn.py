"""Combine a day-identical agent's results: day seeds from DAY_DIR, night seeds from NIGHT_DIR, as symlinks in OUT_DIR.
For agents whose changes are gated on night only (v105-v107 by day == v100), so the day seeds need no re-run.
  python c40/merge_dn.py OUT_DIR DAY_DIR NIGHT_DIR"""
import glob, json, os, sys
out, day, night = (os.path.abspath(x) for x in sys.argv[1:4])
os.makedirs(out, exist_ok=True)
n = [0, 0]
for f in glob.glob(day + "/*.json") + glob.glob(night + "/*.json"):
    is_night = json.load(open(f))["night"]
    if os.path.dirname(f) != (night if is_night else day):
        continue
    dst = os.path.join(out, os.path.basename(f))
    if not os.path.exists(dst):
        os.symlink(f, dst)
    n[is_night] += 1
print(f"{out}: {n[0]} day + {n[1]} night seeds")
