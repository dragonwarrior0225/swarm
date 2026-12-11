"""Bake the submission defaults into a built night-patrol agent dir (as v215): the legacy patrol's own dark-night branch
off (SP_DARK_LEVEL 0), the stand-off night patrol only on dark nights (SP_N_GATE 0.13), plus any flags given.
  python3 n200/bake.py DIR [SP_NAME=VALUE ...]"""
import re, sys, py_compile
d = sys.argv[1]
p = d + "/drone_agent.py"
s = open(p).read()
want = {"SP_DARK_LEVEL": "0.0", "SP_N_GATE": "0.13"}
want.update(dict(a.split("=", 1) for a in sys.argv[2:]))
for name, val in want.items():
    pat = re.compile(r'(os\.environ\.get\("%s", )([^)]*)(\))' % re.escape(name))
    pat2 = re.compile(r'(_flag\("%s", ")([^"]*)("\))' % re.escape(name))
    n1 = len(pat.findall(s)); n2 = len(pat2.findall(s))
    assert n1 + n2 == 1, (name, n1, n2)
    s = pat.sub(lambda m: m.group(1) + val + m.group(3), s) if n1 else pat2.sub(lambda m: m.group(1) + val + m.group(3), s)
    print("baked", name, "=", val)
open(p, "w").write(s)
py_compile.compile(p, doraise=True)
import shutil, os
shutil.rmtree(os.path.join(d, "__pycache__"), ignore_errors=True)
