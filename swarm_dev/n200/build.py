"""Build a night-patrol agent dir: pkg/v151 (the day patrol, defaults baked) with its controller renamed, plus the
night patrol source, the far thermal net and the loop.
  python n200/build.py DST_DIR [NIGHT_SRC] [LOOP_NPY] [THERMAL_ONNX]"""
import os, shutil, sys
dst = sys.argv[1]
src_night = sys.argv[2] if len(sys.argv) > 2 else "/root/swarm_dev/n200/night_src.py"
loop = sys.argv[3] if len(sys.argv) > 3 else "/root/swarm_dev/n200/loop_19_5.npy"
therm = sys.argv[4] if len(sys.argv) > 4 else "/root/swarm_dev/models/thermal_h/last.onnx"
base = "/root/swarm_dev/pkg/v151"
os.makedirs(dst, exist_ok=bool(os.environ.get("REBUILD")))
for f in sorted(os.listdir(base)):
    if f == "drone_agent.py" or f.endswith(".onnx") or f == "park.npz":
        shutil.copy2(os.path.join(base, f), os.path.join(dst, f))
shutil.copy2(therm, os.path.join(dst, "model_night200.onnx"))
shutil.copy2(loop, os.path.join(dst, "loop200.npy"))
p = os.path.join(dst, "drone_agent.py")
s = open(p).read()
assert s.count("class DroneFlightController:") == 1
s = s.replace("class DroneFlightController:", "class LegacyController:")
s = s.rstrip("\n") + "\n" + open(src_night).read()
open(p, "w").write(s)
import py_compile
py_compile.compile(p, doraise=True)
shutil.rmtree(os.path.join(dst, "__pycache__"), ignore_errors=True)
print("built", dst, sorted(os.listdir(dst)), sum(os.path.getsize(os.path.join(dst, f)) for f in os.listdir(dst)) / 1e6, "MB")
