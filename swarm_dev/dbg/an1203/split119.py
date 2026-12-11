"""v119 vs v100 paired night theft mistakes, split into the selection set (seen before v119 was picked) and the
untouched rest. Run from /root/swarm_dev."""
import json, glob, os, math, collections
S = "/tmp/claude-0/-workspace/744727d2-6cd3-4ff2-b757-b358276d31e1/scratchpad"
sel = {tuple(l.split()) for l in open(f"{S}/v119_selection_seeds.txt") if l.strip()}
pairs = [("fresh5", "f5_v100", "f5_v119n"), ("fresh6", "f6_v100", "f6_v119"), ("a1222", "a100", "a119n")]
tot = {"selection": [], "untouched": []}
miss = {k: [0, 0] for k in tot}; fa = {k: [0, 0] for k in tot}
for name, a, b in pairs:
    for f in sorted(glob.glob(f"c40/{b}/*.json")):
        s = os.path.basename(f)[:-5]
        fa_ = f"c40/{a}/{s}.json"
        if not os.path.exists(fa_): continue
        rb, ra = json.load(open(f)), json.load(open(fa_))
        if not rb["night"] or rb["threats"] == 0: continue
        part = "selection" if (b, s) in sel else "untouched"
        tot[part].append((ra["missed"] + ra["fa"], rb["missed"] + rb["fa"], name))
        miss[part][0] += ra["missed"]; miss[part][1] += rb["missed"]; fa[part][0] += ra["fa"]; fa[part][1] += rb["fa"]
for part, rows in tot.items():
    if not rows: print(part, "none"); continue
    d = [y - x for x, y, _ in rows]
    se = math.sqrt(sum(v * v for v in d))
    by = collections.defaultdict(list)
    for x, y, n in rows: by[n].append(y - x)
    print(f"{part:10s} {len(rows):4d} seeds  v100 {sum(x for x, _, _ in rows):4d} (miss {miss[part][0]} FA {fa[part][0]})  "
          f"v119 {sum(y for _, y, _ in rows):4d} (miss {miss[part][1]} FA {fa[part][1]})  diff {sum(d):+d} se {se:.1f}  "
          f"per 100 {100 * sum(d) / len(rows):+.2f}   " + "  ".join(f"{n} {sum(v):+d}/{len(v)}" for n, v in by.items()))
all_rows = tot["selection"] + tot["untouched"]
d = [y - x for x, y, _ in all_rows]
print(f"ALL        {len(all_rows):4d} seeds  diff {sum(d):+d} se {math.sqrt(sum(v * v for v in d)):.1f}  per 100 {100 * sum(d) / len(all_rows):+.2f}")
