"""Wrong 'close look' holds of a mate: was the ledger man's gallery already holding that mate's looks?
python3 dbg/an1209d/close_wrong.py DIR [DIR..]"""
import json, glob, os, sys, collections
C = collections.Counter(); ex = []
flags = collections.Counter()
for d in sys.argv[1:]:
    for f in glob.glob(os.path.join(d, "*.json")):
        j = json.load(open(f))
        if j.get("night") or not j.get("reads") or not any("true" in r for r in j["reads"]): continue
        reps = [r for r in j["reads"] if r.get("report")]
        if len(reps) != len(j["truth_reports"]): continue
        men = []; added = collections.defaultdict(list)       # ledger man -> [(t, true man, how)] looks put down as him
        for r in j["reads"]:
            w, tm = r.get("who"), r.get("true")
            if isinstance(w, int) and w < len(men) and not r.get("by"):
                mt = men[w]
                if r.get("why") == "close look" and tm is not None and mt[0] != tm and mt[1] == "valid":
                    prior = [a for a in added[w] if a[1] == tm]
                    priorany = [a for a in added[w] if a[1] != mt[0]]
                    k = "mate's look already filed under M" if prior else ("another wrong look filed under M" if priorany else "gallery clean (only M's own looks)")
                    C[k] += 1
                    c = next((x for x in r.get("cands") or [] if x[0] == w), None)
                    ex.append((k, os.path.basename(f)[:8], r["t"], "d", r.get("d"), "p", r.get("p"), "cand", c[:4] if c else None, "gather" if r.get("gather") else "", "n looks of M", len(added[w]), [(a[0], a[2]) for a in prior][:3]))
                added[w].append((r["t"], tm, r.get("why") + ("/gather" if r.get("gather") else "")))
                for fl in ("gather", "fused", "watch", "lg", "w"):
                    if r.get(fl): flags[fl] += 1
            if r.get("report"):
                v = j["truth_reports"][len(men)]
                men.append((tm, v["verdict"]))
                added[len(men) - 1].append((r["t"], tm, "report"))
print(dict(C)); print(dict(flags))
for e in sorted(ex)[:40]: print("  ", e)
