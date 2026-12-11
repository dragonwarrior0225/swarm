"""Ceiling of a thermal identity look: for every wrong hold (and repeat) in the v100 baseline logs, do the two men differ
in what the thermal camera can read (top temperature class, bare face, bare hands, bare arms, head piece)?
  python th_ceiling.py OUTFITS_JSONL[,MORE] [DIRS] [day|night]"""
import json, glob, os, sys, collections
os.chdir("/root/swarm_dev")
OUTF = sys.argv[1].split(",")
DIRS = sys.argv[2] if len(sys.argv) > 2 else "a100,f5_v100,f6_v100"
WHEN = sys.argv[3] if len(sys.argv) > 3 else "day"
TOPC = {"tshirt": 30.0, "hoodie": 27.0, "hoodie_up": 27.0, "work_jacket": 25.0, "puffer": 23.5}
HEADC = {"cap": 26.0, "beanie": 26.5, "hair_short": 29.5}
FACEC = {"balaclava": 29.0, "balaclava3": 29.0, "gaiter": 28.0}
outfit = {}
for f in OUTF:
    for line in open(f):
        j = json.loads(line)
        outfit[j["seed"]] = j["men"]

def sig(m):
    g = m["garments"]
    top = next((x for x in g if x in TOPC), None)
    face = next((x for x in g if x in FACEC), None)
    head = next((x for x in g if x in HEADC), None)
    back = next((x.split("_")[0] if x.startswith("backpack") else "coil" for x in g if x.startswith("backpack") or x.startswith("cable_coil")), "none")
    return dict(top=top, topc=TOPC.get(top), face=("bare" if face is None else "covered"), hands=("gloved" if "gloves" in g else "bare"),
                head=("hood" if top == "hoodie_up" else head or "none"), back=back,
                topcol=m["colours"].get(f"pieces/{top}_main"))

rows = collections.defaultdict(list)
miss = collections.Counter()
for D in DIRS.split(","):
    for f in glob.glob(f"c40/{D}/*.json"):
        try:
            r = json.load(open(f))
        except Exception:
            continue
        if not r.get("threats") or "reads" not in r:
            continue
        if ("night" if r["night"] else "day") != WHEN:
            continue
        seed = str(r.get("seed") or os.path.basename(f)[:-5])
        men = []
        valid = {q["who"]["thief"] for q in r["truth_reports"] if q["verdict"] == "valid" and q.get("who")}
        missed = set(range(int(r["threats"]))) - valid
        for x in r["reads"]:
            if "who" not in x:
                continue
            Tq = x.get("true"); thief = isinstance(Tq, int); who = x.get("who")
            if isinstance(who, int) and who < len(men) and thief and men[who] is not None and men[who] != Tq:
                cls = "WRONG hold, man never got" if (Tq in missed and Tq not in men) else "wrong hold, other"
                if seed not in outfit:
                    miss[cls] += 1
                else:
                    o = outfit[seed]
                    rows[cls].append((seed, Tq, men[who], sig(o[Tq]), sig(o[men[who]]), x.get("why"), x.get("t")))
            if x.get("report"):
                men.append(Tq if thief else None)
print(WHEN, "seeds with outfits:", len(outfit), " decisions without outfit:", dict(miss))
for cls, v in rows.items():
    n = len(v)
    c = collections.Counter()
    pairs = set()
    for seed, a, b, sa, sb, why, t in v:
        top = sa["topc"] != sb["topc"]; face = sa["face"] != sb["face"]; hands = sa["hands"] != sb["hands"]
        c["top class differs"] += top
        c["top class differs by >= 2 C"] += abs(sa["topc"] - sb["topc"]) >= 2.0
        c["face differs"] += face; c["hands differ"] += hands
        c["top or face"] += top or face
        c["top or face or hands"] += top or face or hands
        c["nothing thermal differs (top, face, hands)"] += not (top or face or hands)
        c["same top TYPE name"] += sa["top"] == sb["top"]
        c["back differs"] += sa["back"] != sb["back"]
        pairs.add((seed, a, b))
    print(f"{cls}: decisions {n}, distinct (seed, man, held as) pairs {len(pairs)}")
    for k, q in c.items():
        print(f"     {k:44s} {q:4d}  {q / max(1, n):.2f}")
    c2 = collections.Counter()
    for seed, a, b in pairs:
        sa, sb = sig(outfit[seed][a]), sig(outfit[seed][b])
        top = sa["topc"] != sb["topc"]; face = sa["face"] != sb["face"]; hands = sa["hands"] != sb["hands"]
        c2["top class differs"] += top; c2["top or face"] += top or face; c2["top or face or hands"] += top or face or hands
        c2[f"tops {tuple(sorted((sa['top'], sb['top'])))}"] += 1
    print("   by distinct pair:", {k: v for k, v in c2.items() if not k.startswith("tops")})
    print("   top pairs:", sorted(((v, k) for k, v in c2.items() if k.startswith("tops")), reverse=True)[:10])
