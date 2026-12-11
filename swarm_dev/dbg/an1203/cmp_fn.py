"""Paired per-man comparison of two funnel-log dirs on their common seeds.  python3 cmp_fn.py A B [night|day]"""
import json, os, sys, collections, math
os.chdir("/root/swarm_dev")
A, B = sys.argv[1], sys.argv[2]; when = sys.argv[3] if len(sys.argv) > 3 else "night"
common = sorted(set(os.listdir(f"c40/{A}")) & set(os.listdir(f"c40/{B}")))
tot = collections.Counter(); per = collections.Counter(); lost = []; won = []
def info(r):
    got = {q["who"]["thief"] for q in r["truth_reports"] if q["verdict"] == "valid" and q["who"]}
    fa = collections.Counter(q["verdict"] for q in r["truth_reports"] if q["verdict"] != "valid")
    return got, fa
n = 0
for f in common:
    a = json.load(open(f"c40/{A}/{f}")); b = json.load(open(f"c40/{B}/{f}"))
    if a["night"] != (when == "night"): continue
    n += 1
    ga, fa = info(a); gb, fb = info(b)
    tot["A missed"] += a["missed"]; tot["B missed"] += b["missed"]; tot["A fa"] += a["fa"]; tot["B fa"] += b["fa"]
    for k, v in fa.items(): tot["A " + k] += v
    for k, v in fb.items(): tot["B " + k] += v
    for k in range(a["threats"]):
        per[(k in ga, k in gb)] += 1
        if k in ga and k not in gb: lost.append((f[:-5], k))
        if k in gb and k not in ga: won.append((f[:-5], k))
print(f"{when}: common seeds {n}")
print(f"  {A}: missed {tot['A missed']} FA {tot['A fa']}  = {tot['A missed'] + tot['A fa']}   | {B}: missed {tot['B missed']} FA {tot['B fa']} = {tot['B missed'] + tot['B fa']}")
print("  FA kinds:", {k: v for k, v in tot.items() if k[2:] in ("repeat", "no_object", "wrong_class", "not_threat")})
print("  per man (reported by A, by B):", dict(per))
json.dump(dict(lost=lost, won=won), open("/tmp/claude-0/-workspace/744727d2-6cd3-4ff2-b757-b358276d31e1/scratchpad/cmp_fn_men.json", "w"))
