"""Survey the park's fixed terrain once: ground height (world z) on a 1 m grid over the fence and its margin (dev only)."""
import sys, numpy as np, pybullet as p
sys.path.insert(0, "/root/swarm")
from swarm.core.maps.solar import builder
cli = p.connect(p.DIRECT)
world = builder.build_solar_map(seed=0, cli=cli, groups=("terrain",))
terr = world["bodies"].get("terrain", [])
print("terrain bodies", len(terr), "groups", list(world["bodies"]))
fence = builder.solar_fence()
lo, hi = fence.min(0) - 40.0, fence.max(0) + 40.0
RES = 1.0
xs = np.arange(np.floor(lo[0]), np.ceil(hi[0]) + RES, RES)
ys = np.arange(np.floor(lo[1]), np.ceil(hi[1]) + RES, RES)
print("grid", len(xs), "x", len(ys), "origin", xs[0], ys[0])
H = np.full((len(ys), len(xs)), np.nan, dtype=np.float32)
for j, y in enumerate(ys):
    starts = [[x, y, 500.0] for x in xs]; ends = [[x, y, -500.0] for x in xs]
    for i, hit in enumerate(p.rayTestBatch(starts, ends, physicsClientId=cli)):
        if hit[0] in terr:
            H[j, i] = hit[3][2]
print("nan share", np.isnan(H).mean(), "z range", np.nanmin(H), np.nanmax(H))
np.savez_compressed("/root/swarm_dev/terrain/terrain.npz", H=H, x0=xs[0], y0=ys[0], res=RES, fence=fence)
