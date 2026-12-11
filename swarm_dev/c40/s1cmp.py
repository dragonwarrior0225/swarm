"""A candidate run on the S1 test set (195 v100 error seeds + 200 sampled clean seeds) against v100 (c40/a100) on
the same seeds, projected to all 1222 seeds (error seeds fully covered, clean seeds scaled by 1027/200).
  python c40/s1cmp.py DIR [DIR...]"""
import json, glob, os, sys
s1 = open("/root/swarm_dev/c40/s1.txt").read().split()
base = {s: json.load(open(f"/root/swarm_dev/c40/a100/{s}.json")) for s in s1}
err = {s for s, r in base.items() if r["missed"] + r["fa"] > 0}
LISTS = {"s1n_": "s1_night.txt", "s1d_": "s1_day.txt"}
for d in sys.argv[1:]:
    lst = next((v for k, v in LISTS.items() if d.startswith(k)), "s1.txt")
    mine = set(open("/root/swarm_dev/c40/" + lst).read().split())
    n_err_tot = sum(1 for s in err if s in mine)
    n_clean_tot = sum(1 for s in base if s not in err and s in mine)
    clean_pop = 1027 * n_clean_tot / 200      # the clean seeds this run's list stands for
    rows = {}
    for f in glob.glob(f"/root/swarm_dev/c40/{d}/*.json"):
        s = os.path.basename(f)[:-5]
        if s in base: rows[s] = json.load(open(f))
    out = {}
    for part, sel in (("error seeds", lambda s: s in err), ("clean seeds", lambda s: s not in err)):
        ss = [s for s in rows if sel(s)]
        dm = sum(rows[s]["missed"] - base[s]["missed"] for s in ss); df = sum(rows[s]["fa"] - base[s]["fa"] for s in ss)
        out[part] = (len(ss), dm, df)
    ne, dme, dfe = out["error seeds"]; nc, dmc, dfc = out["clean seeds"]
    pm = (dme * (n_err_tot / ne) if ne else 0) + (dmc * clean_pop / nc if nc else 0)
    pf = (dfe * (n_err_tot / ne) if ne else 0) + (dfc * clean_pop / nc if nc else 0)
    print(f"{d} [{lst}]: error seeds {ne}/{n_err_tot}: missed {dme:+d}, FA {dfe:+d} | clean seeds {nc}/{n_clean_tot}: missed {dmc:+d}, FA {dfc:+d} | projected on 1222: missed {173 + pm:.0f} ({pm:+.0f}), FA {61 + pf:.0f} ({pf:+.0f})")
