"""Smoke-test summary of collect131/132 logs against the v100 baseline of the same seed.
  python sm_show.py DIR"""
import json, glob, os, sys, collections
os.chdir("/root/swarm_dev")
d = sys.argv[1]
base = {}
for b in ("a100", "f5_v100", "f6_v100", "f5e_v100", "f6e_v100", "h5_v100", "fn_v100"):
    for f in glob.glob(f"c40/{b}/*.json"):
        base.setdefault(os.path.basename(f), f)
for f in sorted(glob.glob(d + "/*.json")):
    r = json.load(open(f)); s = os.path.basename(f)
    b = json.load(open(base[s])) if s in base else None
    print("=" * 100)
    print("seed", r["seed"], "NIGHT" if r["night"] else "DAY", "threats", r["threats"], "valid", r["valid"], "fa", r["fa"], "missed", r["missed"],
          "cov", round(r["coverage"], 3), "end", r["end"], "landed", r["landed"], "ms p99", r.get("act_ms_p99"), "max", r.get("act_ms_max"))
    if b: print("   v100: valid", b["valid"], "fa", b["fa"], "missed", b["missed"], "cov", round(b["coverage"], 3), "verdicts", b["verdicts"])
    print("   verdicts", r["verdicts"], " errors:", len(r.get("errors", [])) if "errors" in r else "n/a")
    for e in r.get("errors", [])[:3]: print("   ERR", e[0], e[1][-600:])
    for q in r["truth_reports"]:
        print("   report", {k: q[k] for k in q if k in ("t", "verdict", "who", "image", "iou", "frame")})
    for x in r.get("treps", []):
        print("   trep", {k: x.get(k) for k in ("t", "wide", "rng", "th_hits", "xy", "box", "zooms", "n_men")})
    for x in r["reads"]:
        if x.get("extra") or x.get("others") or x.get("image_veto") is not None or x.get("kept") or x.get("gather_first") or x.get("why") == "no look, elsewhere":
            print("   read t", x.get("t"), "true", x.get("true"), "who", x.get("who"), "why", x.get("why"), "p", x.get("p"),
                  {k: x[k] for k in ("extra", "others", "image_veto", "kept", "gather_first") if k in x},
                  "labs", [(l[0], l[1], round(l[4] - l[2]), round(l[5] - l[3]), l[6]) for l in x.get("labs", [])])
    td = collections.Counter()
    for q in r.get("tdets", []):
        if q[1] >= 0.85:
            td[(q[4], "ok" if (q[5] >= 0.5 and q[7]) else "outside" if q[5] >= 0.5 else "badbox")] += 1
    print("   thermal person boxes >= 0.85:", dict(td))
