"""v252 = v251 + by day the main camera looks further ahead (tilt DAY_TILT_DEG, default -32 instead of -45): men are seen
and close-up'd from 40-90 m, before the drone is near enough to be heard (2026-12-09; coverage still holds every cell: a
cell counts within ~19 m over the ground, the frame's foot is then 10 m ahead).   python3 n200/mk36.py SRC_PY DST_PY"""
import sys
src, dst = sys.argv[1], sys.argv[2]
s = open(src).read()


def rep(old, new, count=1):
    global s
    assert s.count(old) == count, (old[:70], s.count(old))
    s = s.replace(old, new)


rep("DOCK_DAY_M = 0.3 ", """DAY_TILT_DEG = float(os.environ.get("SP_DAY_TILT", -32.0))          # by day: the main camera's tilt on the sweep
DOCK_DAY_M = 0.3 """)
rep("        action[GIMBAL] = (NIGHT_TILT_DEG if self.day is False else TILT_DEG) / 90.0\n",
    "        action[GIMBAL] = (NIGHT_TILT_DEG if self.day is False else DAY_TILT_DEG if self.day_docked else TILT_DEG) / 90.0\n")
rep('"""Swarm Sentinel agent v251 (', '"""Swarm Sentinel agent v252 (v251 + by day the camera tilted -32: far first looks) -- v251 (')
open(dst, "w").write(s)
print("ok")
