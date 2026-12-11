"""Close-ups of v100 that showed nobody in the middle although a thief stood elsewhere in the picture (aim off: walking
men, far tracks).  Per such read: where his truth box was, its size, whether fully inside the picture; then whether the
man was ever reported, and how many such reads the never-reported men had.  python offcentre.py [day|night]"""
import json, glob, os, sys, collections, math
os.chdir("/root/swarm_dev")
when = sys.argv[1] if len(sys.argv) > 1 else "day"
seen = set(); n_reads = 0; n_empty = 0; off = []; seeds = 0
per_man = collections.defaultdict(list)
state = {}
for d in ("a100", "f5_v100", "f6_v100"):
    for f in sorted(glob.glob(f"c40/{d}/*.json")):
        s = os.path.basename(f)
        if s in seen: continue
        seen.add(s)
        r = json.load(open(f))
        if r["night"] != (when == "night") or not r["threats"]: continue
        seeds += 1
        got = {q["who"]["thief"]: q["t"] for q in r["truth_reports"] if q["verdict"] == "valid" and q.get("who")}
        for x in r["reads"]:
            n_reads += 1
            if isinstance(x.get("true"), int): continue           # the middle box was a thief
            if x.get("p", 0.0) >= 0.45: continue                    # a person in the middle (bad box / not a thief): not this case
            n_empty += 1
            for l in x.get("labs") or []:
                if l[0] != "thief" or not l[6]: continue
                w, h = l[4] - l[2], l[5] - l[3]
                cx, cy = (l[2] + l[4]) / 2, (l[3] + l[5]) / 2
                whole = l[2] > 4 and l[3] > 4 and l[4] < 636 and l[5] < 476
                if max(w, h) < 40: continue
                k = l[1]
                rec = (s[:8], x["t"], k, round(math.hypot(cx - 320, cy - 240)), round(w), round(h), whole, bool(x.get("far")), x.get("dog", 0.0), k in got and got[k] < x["t"])
                off.append(rec); per_man[(s[:8], k, k in got)].append(rec)
print(when, "theft seeds", seeds, "close-ups", n_reads, "with nobody in the middle", n_empty)
print("  of them a thief (inside, box >= 40 px) elsewhere in the picture:", len(off), " whole box in the picture:", sum(o[6] for o in off),
      " already reported then:", sum(o[9] for o in off))
fresh = [o for o in off if not o[9]]
print("  not yet reported then:", len(fresh), " whole:", sum(o[6] for o in fresh), " far aim:", sum(o[7] for o in fresh),
      " offsets px (quartiles):", sorted(o[3] for o in fresh)[len(fresh) // 4::max(1, len(fresh) // 4)][:3])
men_never = [(k, v) for k, v in per_man.items() if not k[2]]
print("  never-reported men with such a close-up:", len(men_never), " (with a whole box:", sum(1 for k, v in men_never if any(o[6] for o in v)), ")")
later = sum(1 for k, v in per_man.items() if k[2] and any(not o[9] for o in v))
print("  men reported only later (after such a close-up):", later)
for k, v in men_never[:25]: print("    ", k[0], "man", k[1], [(o[1], "off", o[3], "box", o[4], o[5], "whole" if o[6] else "cut", "far" if o[7] else "near") for o in v][:5])
