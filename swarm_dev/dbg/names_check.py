"""Names a module's functions read that are neither local, nor module globals, nor builtins.
  python dbg/names_check.py AGENT_PY [CLASS]"""
import ast, builtins, importlib.util, sys
path = sys.argv[1]
only = sys.argv[2] if len(sys.argv) > 2 else None
spec = importlib.util.spec_from_file_location("agent_check", path)
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)
tree = ast.parse(open(path).read())
known = set(vars(mod)) | set(dir(builtins))
bad = set()


def local_names(fn):
    out = {a.arg for a in fn.args.args + fn.args.kwonlyargs}
    if fn.args.vararg: out.add(fn.args.vararg.arg)
    if fn.args.kwarg: out.add(fn.args.kwarg.arg)
    for node in ast.walk(fn):
        if isinstance(node, ast.Name) and isinstance(node.ctx, (ast.Store, ast.Del)):
            out.add(node.id)
        elif isinstance(node, (ast.FunctionDef, ast.ClassDef)):
            out.add(node.name)
        elif isinstance(node, ast.ExceptHandler) and node.name:
            out.add(node.name)
        elif isinstance(node, (ast.Import, ast.ImportFrom)):
            out.update((a.asname or a.name).split(".")[0] for a in node.names)
        elif isinstance(node, ast.arg):
            out.add(node.arg)
    return out


for top in tree.body:
    if only and not (isinstance(top, ast.ClassDef) and top.name == only):
        continue
    for fn in ast.walk(top):
        if isinstance(fn, (ast.FunctionDef, ast.Lambda)) and not isinstance(fn, ast.Lambda):
            loc = local_names(fn)
            for node in ast.walk(fn):
                if isinstance(node, ast.Name) and isinstance(node.ctx, ast.Load) and node.id not in loc and node.id not in known:
                    bad.add((fn.name, node.id, node.lineno))
print("undefined names:", sorted(bad) if bad else "none")
