"""Training and validation seed lists from the pool's theft seeds that passed the 6.1 seed check (not the eval seeds)."""
import csv, glob, json, os, random
D = glob.glob(os.path.expanduser("~/.cache/swarm/seed_checks/*-c16"))[0]
prof = {int(r["seed"]): r for r in csv.DictReader(open("profiles.tsv"), delimiter="\t")}
order = [int(x) for x in open("order_check.txt").read().split()]
ev = set(int(x) for x in open("evpool340.txt").read().split())
pool = set(int(x) for x in open("pool.txt").read().split())
ok, failed, unjudged = [], [], 0
for s in order:
    if s not in pool or s in ev or prof[s]["theft"] != "1":
        continue
    try:
        v = json.load(open(f"{D}/{s}.json"))
    except FileNotFoundError:
        unjudged += 1
        continue
    (ok if v["passed"] else failed).append(s)
print(f"theft pool seeds: {len(ok)} passed, {len(failed)} failed, {unjudged} not judged yet")
val, train = ok[:60], ok[60:]
open("/root/swarm_dev/c62_val_seeds.txt", "w").write("\n".join(map(str, val)) + "\n")
open("/root/swarm_dev/c62_seeds.txt", "w").write("\n".join(map(str, train)) + "\n")
for name, ss in (("val", val), ("train", train)):
    n = sum(prof[s]["night"] == "1" for s in ss)
    crews = {}
    for s in ss:
        crews[prof[s]["crew"]] = crews.get(prof[s]["crew"], 0) + 1
    print(name, len(ss), "night", n, "crews", dict(sorted(crews.items())))
