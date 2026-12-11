"""Miss causes and FA types for v100 vs v119 on the selection set vs the untouched rest (night theft, paired)."""
import json, glob, os, collections
S = "/tmp/claude-0/-workspace/744727d2-6cd3-4ff2-b757-b358276d31e1/scratchpad"
sel = {tuple(l.split()) for l in open(f"{S}/v119_selection_seeds.txt") if l.strip()}
def cause(r, k):
    st = r["stages"][str(k)]
    reads = [x for x in r["reads"] if x.get("true") == k]
    ran = any("run" in s2 for s2 in st); hid = any("hide" in s2 for s2 in st)
    if not reads: return "never zoomed"
    if any(isinstance(x.get("who"), int) for x in reads if x.get("inside") is not False): return "held"
    if any(x.get("unsure") for x in reads): return "unsure"
    if any(x.get("partial") for x in reads): return "partial"
    if any(x.get("deferred") for x in reads) or all(x.get("inside") is False for x in reads): return "fence"
    return "not confirmed"
if __name__ == '__main__':
    res = {p: {"v100": collections.Counter(), "v119": collections.Counter()} for p in ("selection", "untouched")}
    for a, b in [("f5_v100", "f5_v119n"), ("f6_v100", "f6_v119"), ("a100", "a119n")]:
        for f in glob.glob(f"c40/{b}/*.json"):
            s = os.path.basename(f)[:-5]
            fa = f"c40/{a}/{s}.json"
            if not os.path.exists(fa): continue
            rb, ra = json.load(open(f)), json.load(open(fa))
            if not rb["night"] or rb["threats"] == 0: continue
            part = "selection" if (b, s) in sel else "untouched"
            for tag, r in (("v100", ra), ("v119", rb)):
                got = {q["who"]["thief"] for q in r["truth_reports"] if q["verdict"] == "valid" and q["who"]}
                for k, st in r["stages"].items():
                    if int(k) in got or sum(c for s2, c in st.items() if not s2.startswith("out:")) == 0: continue
                    res[part][tag]["miss: " + cause(r, int(k))] += 1
                for v in r["verdicts"]:
                    if v != "valid": res[part][tag]["FA: " + v] += 1
                res[part][tag]["seeds"] += 1
    for part in res:
        keys = sorted(set(res[part]["v100"]) | set(res[part]["v119"]))
        print(part, "  ".join(f"{k} {res[part]['v100'][k]}/{res[part]['v119'][k]}" for k in keys))
