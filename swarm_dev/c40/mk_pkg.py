"""Build a package dir from an agent dir with the eval defaults baked in (as pkg/v100):
  python3 c40/mk_pkg.py SRC_DIR PKG_DIR "first docstring line"
Copies drone_agent.py, *.onnx, park.npz; bakes SP_DEFER_ENTRY 1, SP_LINGER 1, SP_PLO_N 0.6."""
import os, shutil, sys
src, dst, title = sys.argv[1], sys.argv[2], sys.argv[3]
os.makedirs(dst, exist_ok=False)
for f in sorted(os.listdir(src)):
    if f == "drone_agent.py" or f.endswith(".onnx") or f == "park.npz":
        shutil.copy2(os.path.join(src, f), os.path.join(dst, f))
p = os.path.join(dst, "drone_agent.py"); s = open(p).read()
subs = [('DEFER_ENTRY = _flag("SP_DEFER_ENTRY", "0")', 'DEFER_ENTRY = _flag("SP_DEFER_ENTRY", "1")'),
        ('LINGER = _flag("SP_LINGER", "0")', 'LINGER = _flag("SP_LINGER", "1")'),
        ('P_LO_NIGHT = float(os.environ.get("SP_PLO_N", P_LO))', 'P_LO_NIGHT = float(os.environ.get("SP_PLO_N", 0.6))')]
for a, b in subs:
    assert s.count(a) == 1, a
    s = s.replace(a, b)
assert s.startswith('"""')
first_end = s.index("a full patrol that finds people")
s = '"""' + title + ": " + s[first_end:]
open(p, "w").write(s)
print("built", dst, sorted(os.listdir(dst)))
