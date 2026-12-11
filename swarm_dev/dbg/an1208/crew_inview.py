"""Crew watch check per arm: after the first report and before the loop, on crew nights (2+), the share of thermal
frames in which every man inside the fence is in the picture, and the mean share of inside men in the picture.
  python3 dbg/an1208/crew_inview.py DIR [DIR ...] [--common]"""
import json, os, sys, glob, csv, collections
import numpy as np
os.chdir("/root/swarm_dev")
STYLE = {}
for _f in ("seedpool/new8000.tsv", "seedpool/new3000.tsv", "seedpool/gen1208/seeds20k.tsv"):
    STYLE.update({row["seed"]: row["style"] for row in csv.DictReader(open(_f), delimiter="\t")})
dirs = [a for a in sys.argv[1:] if not a.startswith("--")]
sets = {d: {os.path.basename(f)[:-5] for f in glob.glob(f"{d}/*.json")} for d in dirs}
keep = set.intersection(*sets.values()) if "--common" in sys.argv else None
for d in dirs:
    allin, share, nfl = [], [], 0
    by_style = collections.defaultdict(list)
    for s in sorted(keep if keep is not None else sets[d]):
        try:
            r = json.load(open(f"{d}/{s}.json"))
        except Exception:  # noqa: BLE001
            continue
        if "truth_reports" not in r or int(r["threats"]) < 2 or not r["truth_reports"]:
            continue
        t_rep = min(q["t"] for q in r["truth_reports"])
        st = {round(fr["t"], 2): fr["stage"] for fr in r["nframes"]}
        rows = sorted(r["timeline"], key=lambda row: row[0])
        nfl += 1
        for fr in r["tframes"]:
            t = fr["t"]
            if t < t_rep or st.get(round(t, 2)) != "lighthouse":
                continue
            # men inside at this time (timeline rows are every ~1 s: take the last row at or before t)
            row = None
            for rr in rows:
                if rr[0] <= t:
                    row = rr
                else:
                    break
            if row is None:
                continue
            ins = [k for k, m in enumerate(row[2:]) if m is not None and m[3]]
            if not ins:
                continue
            vis = {int(l[1]) for l in fr["labs"] if l[0] == "thief"}
            n_in = sum(1 for k in ins if k in vis)
            allin.append(n_in == len(ins)); share.append(n_in / len(ins))
            by_style[STYLE.get(s, "?")].append(n_in / len(ins))
    print(f"{d}: crew nights {nfl}, frames {len(allin)} | all inside men in the picture {np.mean(allin) if allin else float('nan'):.0%}"
          f" | share of inside men in the picture {np.mean(share) if share else float('nan'):.0%}"
          + " | by style: " + ", ".join(f"{k} {np.mean(v):.0%} ({len(v)})" for k, v in sorted(by_style.items())))
