"""Moon light (lux on level ground) of every night seed, straight from the seed (no world is built).
  python moon_all.py > c40/moon_lux.json      ({seed: [lux, diffuse, sun height]})"""
import sys, json, glob, os
sys.path.insert(0, "/root/swarm_dev")
os.chdir("/root/swarm_dev")
from swarm.challenge_families.solar_patrol import camera, park, wind
seeds = [ln.split()[2] for ln in open("c40/queue_x135n.txt")]
out = {}
for s in seeds:
    sun = wind.seeded_sun(int(s), park.NIGHT_SHARE)
    if not sun.night: continue
    out[s] = [round(float(camera.moon_lux(sun)), 5), round(float(sun.diffuse), 4), round(float(sun.direction[2]), 4)]
json.dump(out, sys.stdout)
