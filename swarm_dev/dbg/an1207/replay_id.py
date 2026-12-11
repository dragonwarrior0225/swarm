"""Offline replay of the night patrol's who-is-who rules on logged flights (development tool).

The logged thermal detections of each stand-off flight (c40/h3_v215 dark, c40/h1_v213 dark / dim / moon) are fed again,
frame by frame, through the agent's own _associate / _ledger / _choose, and every report it would press is judged with
the logged judge boxes (IoU >= 0.5; valid / repeat / no_object / wrong_class / not_threat). The camera is where it was in
the real flight, so this tests the reporting rules alone, in seconds per flight.

  python3 dbg/an1207/replay_id.py AGENT_DIR "SP_X=1,SP_Y=2" OUT_JSON [dark|dim|moon|all] [PROCS]
"""
import importlib.util, json, os, sys, collections, math
import numpy as np
os.chdir("/root/swarm_dev")
agent_dir, envs, out = sys.argv[1], sys.argv[2], sys.argv[3]
which = sys.argv[4] if len(sys.argv) > 4 else "all"
procs = int(sys.argv[5]) if len(sys.argv) > 5 else 40
for kv in [e for e in envs.split(",") if e]:
    k, v = kv.split("=", 1)
    os.environ[k] = v
os.environ["SP_N_DEBUG"] = "0"
spec = importlib.util.spec_from_file_location("agent_replay", os.path.join(agent_dir, "drone_agent.py"))
A = importlib.util.module_from_spec(spec)
spec.loader.exec_module(A)
for kv in [e for e in os.environ.get("RP_SET", "").split(",") if e]:      # RP_SET="N_ENTRY_GAP_S=2.6,..": module constants that have no SP_ flag
    k, v = kv.split("=", 1)
    assert hasattr(A, k), k
    setattr(A, k, type(getattr(A, k))(float(v)))

ORACLE = os.environ.get("RP_ORACLE", "0") == "1"
PAIRDET = os.environ.get("RP_PAIRDET", "0") == "1"     # bound: every man of a touching/overlapping pair gets his own box
PAIR_PX = float(os.environ.get("RP_PAIR_PX", "14"))     # ... if his visible box is this tall
PAIR_GAP = float(os.environ.get("RP_PAIR_GAP", "4"))    # ... and the two boxes are this close (px)
PAIR_P = [float(v) for v in os.environ["RP_PAIR_P"].split(",")] if os.environ.get("RP_PAIR_P") else None  # touch,overlap,overlap>0.2: share parted (conditional on the shipped net NOT parting them)
XORACLE = os.environ.get("RP_XORACLE", "0") == "1"   # bound: the crossing resolver swaps exactly when the truth says so
XHIST = os.environ.get("RP_XHIST", "0") == "1"      # dump, per track id, the man (truth) its figure was in each frame
JOINLOG = os.environ.get("RP_JOINLOG", "0") == "1"  # log joins onto reported tracks / of reported men, with the truth
XLOG = os.environ.get("RP_XLOG", "0") == "1" or XORACLE or XHIST or JOINLOG         # crossing resolver (SP_N_XRES): check each keep/cross decision against the truth
HELDALL = os.environ.get("RP_HELDALL", "0") == "1"   # with RP_HELDLOG: log every held report-quality figure (reported or not)
HELDLOG = os.environ.get("RP_HELDLOG", "0") == "1" or HELDALL   # log, for held frames of unreported men, the reported man who explains them
if os.environ.get("RP_NOHELD", "0") == "1":          # bound probe: the 'held' rule never blocks (a reported man out of view explains nothing)
    A.NightPatrol._explained = lambda self, tr, xy, r, tf: False
REACH_Q = os.environ.get("RP_REACH", "")             # motion-model held rule: reach = quantile curve of true thief moves (still / moving)
if REACH_Q:
    _RT = json.load(open("/root/swarm_dev/dbg/an1208/reach_table.json"))[REACH_Q]
    _STILL_M = float(os.environ.get("RP_STILL_M", "3.0"))

    def _reach_explained(self, tr, xy, r, tf):
        notmen = tr.get("notmen") or ()
        for M in self.men:
            if M["tid"] == tr["id"]:
                return True
            if M["seen"] == self.frame_id or M["id"] in notmen:
                continue
            mt = next((z for z in reversed(self.tracks) if z["id"] == M["tid"]), None)
            still = False
            if mt is not None:
                pts = [p_ for t_, p_ in mt["trail"] if M["t"] - 5.0 <= t_ <= M["t"]]
                if len(pts) >= 3:
                    P_ = np.asarray(pts)
                    still = float(np.max(np.hypot(*(P_ - P_.mean(axis=0)).T))) < _STILL_M
            dt = max(0.0, tf - M["t"])
            curve = _RT["still" if still else "moving"]
            rr = float(np.interp(dt, _RT["dt"], curve)) if dt <= _RT["dt"][-1] else curve[-1] + (dt - _RT["dt"][-1]) * 0.5
            if float(np.hypot(*(xy - M["xy"]))) <= A.N_REACH_M + A.N_REACH_R * r + rr:
                return True
        return False
    A.NightPatrol._explained = _reach_explained
COUNTORACLE = os.environ.get("RP_COUNTORACLE", "0") == "1"   # bound probe: a perfect entry counter; 'held' only while no unreported man is inside
A._RP_EXTRA = 0
if COUNTORACLE:
    _orig_explained = A.NightPatrol._explained
    _RULE = int(os.environ.get("RP_COUNTRULE", "0"))   # 0 any held figure, 1 born after the latest report, 2 and born at the fence

    def _count_explained(self, tr, xy, r, tf):
        if A._RP_EXTRA > 0:
            last = max([M["rep_t"] for M in self.men] or [-1.0])
            if _RULE == 0 or (tr["born"] > last and (_RULE == 1 or (tr["entry"] and tr["born_in"] <= 3.0))):
                return False
        return _orig_explained(self, tr, xy, r, tf)
    A.NightPatrol._explained = _count_explained
FEAT = os.environ.get("RP_FEAT", "0") == "1"           # dump features + truth of held-back candidates (newman_feat.py)
MODEL = os.environ.get("RP_MODEL", "")                 # pickle (model, tau, whys): report a held-back candidate when P(new) > tau
sys.path.insert(0, "/root/swarm_dev/dbg/an1207")
import newman_feat as NF  # noqa: E402
if MODEL:
    import pickle
    _MDL, _TAU, _MWHY = pickle.load(open(MODEL, "rb"))
ROWS = os.environ.get("RP_ROWS", "0") == "1"
WHYS = ["None", "score", "small", "edge", "hits", "dog", "short", "big", "fence", "dock", "height", "crowded", "mixed", "held", "wait", "cross"]
if ORACLE:
    import inspect, textwrap
    _OM = os.environ.get("RP_ORACLE_MODE", "all")   # all | take (only when the track's man is not in this frame) | swap (only when he is)
    _OREP = os.environ.get("RP_ORACLE_REP", "0")    # 1: only for reported tracks; 2: also when the figure is a man already reported (truth)
    A._RP_REPORTED = set()
    def _omode(tr, seen, o=None):
        if _OREP == "1" and not tr["reported"]:
            return False
        if _OREP == "2" and not tr["reported"] and not (o is not None and o.get("who") is not None and o["who"][0] == "thief" and int(o["who"][1]) in A._RP_REPORTED):
            return False
        if _OM == "all":
            return True
        inframe = any(q.get("who") == tr.get("who") for q in seen)
        return inframe if _OM == "swap" else not inframe
    A._omode = _omode
    src = textwrap.dedent(inspect.getsource(A.NightPatrol._associate))
    a = """            if al <= gate and ac <="""
    assert src.count(a) == 1
    src = src.replace(a, """            if o.get("who") != tr.get("who") and _omode(tr, seen, o):
                continue
            if al <= gate and ac <=""")
    b = """        self._evidence(tr, o)
        self.tracks.append(tr)"""
    assert src.count(b) == 1
    src = src.replace(b, """        tr["who"] = o.get("who")
        self._evidence(tr, o)
        self.tracks.append(tr)""")
    ns = {}
    exec(src, A.__dict__, ns)
    A.NightPatrol._associate = ns["_associate"]
    if hasattr(A.NightPatrol, "_associate2"):        # the joint tracker (SP_N_TRK=1) needs the same oracle
        src2 = textwrap.dedent(inspect.getsource(A.NightPatrol._associate2))
        assert src2.count(a) == 1
        src2 = src2.replace(a, """            if o.get("who") != tr.get("who") and _omode(tr, seen, o):
                continue
            if al <= gate and ac <=""")
        b2 = """        self.next_id += 1
        self._evidence(tr, o)
        self.tracks.append(tr)"""
        assert src2.count(b2) == 1
        src2 = src2.replace(b2, """        self.next_id += 1
        tr["who"] = o.get("who")
        self._evidence(tr, o)
        self.tracks.append(tr)""")
        b3 = """        self._evidence(tr, o)
        o["tr"] = tr"""
        if os.environ.get("RP_ORACLE_FOLLOW", "1") == "1":    # the track's man is the man of its latest figure (not frozen at birth)
            assert src2.count(b3) == 1
            src2 = src2.replace(b3, """        if o.get("who") is not None:
            tr["who"] = o.get("who")
        self._evidence(tr, o)
        o["tr"] = tr""")
        ns2 = {}
        exec(src2, A.__dict__, ns2)
        A.NightPatrol._associate2 = ns2["_associate2"]
plan = json.load(open("c40/confirm215.json")); h1 = json.load(open("c40/confirm161.json"))
sets = []
if which in ("dark", "all"):
    sets += [("h3_v215", s, "dark") for s in plan["dark_theft"]] + [("h1_v213", s, "dark") for s in h1["dark_theft_fresh"]]
if which in ("dim", "all"):
    sets += [("h1_v213", s, "dim") for s in h1["dim_theft_fresh"]]
if which in ("moon", "all"):
    sets += [("h1_v213", s, "moon") for s in h1["moon_theft_dev"]]
if which in ("empty", "all"):
    sets += [("h3_v215", s, "empty") for s in plan.get("dark_empty", [])]
if which == "k223":   # the 700 + 180 fresh v223 flights of c40/confirm223.json (dim and moonlit both labelled "moon")
    _p = json.load(open("c40/confirm223.json"))
    for s in _p["stage1_theft"] + _p["stage2_theft"]:
        sets.append(("k223_t", s, "dark" if json.load(open(f"c40/k215_t/{s}.json")).get("mode") == "night" else "moon"))
    sets += [("k223_e", s, "empty") for s in _p["stage1_empty"]]
if which == "c1208s2":  # v233's 405 STAGE-2 confirmation flights (stage 2 completed 2026-12-08; not used to build v243)
    _p = json.load(open("c40/confirm1208.json"))
    sets += [("conf_cand_t", s, "moon") for v in _p["stage2_theft"].values() for s in v]
if which.startswith("d9:"):  # 2026-12-09 dev sets c40/dev1209.json (d9_) + c40/dev1209b.json (d9b_), flights of one agent: "d9:v246"
    _ag = which.split(":")[1]
    for _pf, _pl in (("d9_", "c40/dev1209.json"), ("d9b_", "c40/dev1209b.json")):
        sets += [(_pf + _ag, s, "moon") for v in json.load(open(_pl))["seeds"].values() for s in v]
if which == "c1208":  # v233's 400 + 100 STAGE-1 confirmation flights of c40/confirm1208.json (stage 2 is not read here)
    _p = json.load(open("c40/confirm1208.json"))
    sets += [("conf_cand_t", s, "moon") for v in _p["stage1_theft"].values() for s in v]
    sets += [("conf_cand_e", s, "empty") for s in _p["empty"]]


def iou(a, b):
    w = max(0.0, min(a[2], b[2]) - max(a[0], b[0])); h = max(0.0, min(a[3], b[3]) - max(a[1], b[1]))
    s = w * h; u = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - s
    return s / u if u > 0 else 0.0


def _gap(a, b):
    dx = max(0.0, max(a[0], b[0]) - min(a[2], b[2])); dy = max(0.0, max(a[1], b[1]) - min(a[3], b[3]))
    return math.hypot(dx, dy)


def _pairdet(seen, labs, eye):
    th = [l for l in labs if l[0] == "thief" and l[7] is not None and (l[5] - l[3]) >= PAIR_PX]
    fix = set()
    for i in range(len(th)):
        for j in range(i + 1, len(th)):
            a, b = th[i], th[j]
            if _gap(a[2:6], b[2:6]) > PAIR_GAP:
                continue
            ma = [n for n, o in enumerate(seen) if o["c"] == 0 and iou(o["box"], a[2:6]) >= 0.5]
            mb = [n for n, o in enumerate(seen) if o["c"] == 0 and iou(o["box"], b[2:6]) >= 0.5]
            if any(p != q for p in ma for q in mb):
                continue
            if PAIR_P is not None:                     # a real detector: it parts such a pair with this chance
                ov = iou(a[2:6], b[2:6])
                pk = PAIR_P[2] if ov > 0.2 else (PAIR_P[1] if ov > 0 else PAIR_P[0])
                u = (hash((round(float(a[2]), 1), round(float(b[2]), 1), round(float(eye[0]), 2), round(float(eye[1]), 2))) % 10007) / 10007.0
                if u >= pk:
                    continue
            fix.update((i, j))
    if not fix:
        return seen
    men = [th[k] for k in sorted(fix)]
    gone = [o for o in seen if any(iou(o["box"], m[2:6]) >= 0.3 for m in men)]
    if not gone:
        return seen
    keep = [o for o in seen if o not in gone]
    tpl = max(gone, key=lambda o: o["s"])
    for m in men:
        xy = np.array(m[7], dtype=np.float64)
        horiz = float(np.hypot(*(xy - eye[:2])))
        hp = float(np.hypot(*(tpl["xy"] - eye[:2])))
        dz = math.sqrt(max(1.0, tpl["r"] ** 2 - hp ** 2))
        r = math.hypot(horiz, dz)
        dep = math.asin(min(1.0, dz / max(1e-6, r)))
        g = (xy - eye[:2]) / max(1e-6, horiz)
        hm = (m[5] - m[3]) * A.N_PIX * r / max(0.3, math.cos(dep))
        o = dict(c=0, s=max(0.85, tpl["s"]), box=tuple(float(v) for v in m[2:6]), xy=xy, r=r, dep=dep, tr=None, other=0.0, hm=hm,
                 inb=tpl["inb"], in_lo=tpl["in_lo"], in_hi=tpl["in_hi"], why=None, g=g)
        o["p"], o["d"] = o["s"], 0.0
        keep.append(o)
    return keep


def replay(job):
    d, seed, cls = job
    try:
        r = json.load(open(f"c40/{d}/{seed}.json"))
    except Exception:  # noqa: BLE001
        return None
    if "truth_reports" not in r or r.get("mode") != "night":
        return None
    P = object.__new__(A.NightPatrol)
    P.reset()
    truth = {x["t"]: x for x in r["tframes"]}
    _ent = {}                                          # count oracle: second each man first stands inside
    for _row in r.get("timeline") or []:
        for _m, _v in enumerate(_row[2:]):
            if _m not in _ent and _v is not None and _v[3] == 1:
                _ent[_m] = _row[0]
    reported, verdicts, whys, agains, rows = set(), [], {}, [], []
    A._RP_REPORTED = reported
    heldlog = []
    heldall = []
    xev, _xhist, joins, births = [], {}, [], []
    _tl = {round(_row[0]): _row for _row in (r.get("timeline") or [])}
    feats_out = []
    for fr in r["nframes"]:
        t = fr["t"]
        P.frame_id += 1
        P.queue = []
        P.tf = t
        eye = np.asarray(fr["eye"], dtype=np.float64)
        P.eye = eye
        P.stage = fr["stage"]
        seen = []
        for q in fr["dets"]:
            c, s, x0, y0, x1, y1, x, y, rr, _tid, other, _why, hm, inb, lo, hi = q
            xy = np.array([x, y], dtype=np.float64)
            g = xy - eye[:2]
            g = g / max(1e-6, float(np.hypot(*g)))
            o = dict(c=int(c), s=float(s), box=(float(x0), float(y0), float(x1), float(y1)), xy=xy, r=float(rr), dep=0.0, tr=None,
                     other=float(other), hm=float(hm), inb=float(inb), in_lo=float(lo), in_hi=float(hi), why=None, g=g)
            o["p"], o["d"] = (o["s"], o["other"]) if o["c"] == 0 else (o["other"], o["s"])
            seen.append(o)
        if PAIRDET:                                    # bound: a detector that gives each man of a touching pair his own box
            seen = _pairdet(seen, (truth.get(t) or {}).get("labs") or [], eye)
        if ORACLE:
            labs0 = (truth.get(t) or {}).get("labs") or []
            for o in seen:
                best = max(labs0, key=lambda l: iou(o["box"], l[2:6]), default=None)
                o["who"] = (best[0], best[1]) if best is not None and iou(o["box"], best[2:6]) >= 0.3 else None
        labs_all = (truth.get(t) or {}).get("labs") or []
        for M in P.men:
            M["t_old"], M["xy_old"] = M["t"], M["xy"].copy()
        n_log0 = len(P.log)
        if JOINLOG:
            _snap = {tr["id"]: dict(t=tr["t"], xy=tr["xy"].copy(), vel=np.asarray(tr["vel"], dtype=np.float64).copy(), rep=bool(tr["reported"]),
                                    hits=tr["hits"], born=tr["born"], rep_t=tr["rep_t"], mix=tr.get("mix"), entry=bool(tr["entry"]),
                                    still=float(np.hypot(*(tr["trail"][-1][1] - tr["trail"][0][1]))) if tr["trail"] else 0.0,
                                    span=(tr["trail"][-1][0] - tr["trail"][0][0]) if tr["trail"] else 0.0)
                     for tr in P.tracks if not tr["dead"]}
        if XORACLE:
            def _orc(a, b, seen=seen, labs_all=labs_all):
                def now(trk):
                    o = next((q for q in seen if q["tr"] is trk), None)
                    if o is None:
                        return None
                    best = max(labs_all, key=lambda l: iou(o["box"], l[2:6]), default=None)
                    return (int(best[1]) if best[0] == "thief" else -1) if best is not None and iou(o["box"], best[2:6]) >= 0.3 else None
                t0x = min(a["xs"]["t0"], b["xs"]["t0"])
                def pre(tid):
                    c = collections.Counter(w for tt, w in _xhist.get(tid, []) if t0x - 4.0 <= tt < t0x and w is not None)
                    return c.most_common(1)[0][0] if c else None
                pa, pb, na, nb = pre(a["id"]), pre(b["id"]), now(a), now(b)
                return None not in (pa, pb, na, nb) and pa != pb and na == pb and nb == pa
            A._XORACLE = _orc
        P._associate(seen, t)
        if XLOG:                                       # crossing resolver: who each track id followed, and was each decision right
            _who = {}
            for o in seen:
                if o["tr"] is None:
                    continue
                best = max(labs_all, key=lambda l: iou(o["box"], l[2:6]), default=None)
                _who[o["tr"]["id"]] = (int(best[1]) if best[0] == "thief" else -1) if best is not None and iou(o["box"], best[2:6]) >= 0.3 else None
            for ev in P.log[n_log0:]:
                if ev.get("what") != "cross":
                    continue
                def _pre(tid):
                    c = collections.Counter(w for t0, w in _xhist.get(tid, []) if ev["t0"] - 4.0 <= t0 < ev["t0"] and w is not None)
                    return c.most_common(1)[0][0] if c else None
                pa, pb = _pre(ev["a"]), _pre(ev["b"])
                na = _who.get(ev["b"] if ev["swap"] else ev["a"])     # the figure now at track a's place
                nb = _who.get(ev["a"] if ev["swap"] else ev["b"])
                need = None if None in (pa, pb, na, nb) or pa == pb or na == nb else (na == pb and nb == pa)
                xev.append(dict(t=t, t0=ev["t0"], a=ev["a"], b=ev["b"], pa=pa, pb=pb, na=na, nb=nb, need=need, swap=ev["swap"],
                                keep=ev["keep"], cross=ev["cross"], rep=ev["rep"]))
            if JOINLOG:
                _inframe = set(_who.values())
                _nd = len(seen)
                for o in seen:
                    trk = o["tr"]
                    if trk is not None and trk["id"] not in _snap:      # a birth: near a reported track?
                        near = [(float(np.hypot(*(o["xy"] - q["tr"]["xy"]))), q) for q in seen if q["tr"] is not None and q is not o and q["tr"]["reported"]]
                        near = [(d_, q) for d_, q in near if d_ <= 5.0]
                        if near:
                            d_, q = min(near, key=lambda z: z[0])
                            R = q["tr"]
                            def _maj(tid, lo, hi):
                                c = collections.Counter(w for tt, w in _xhist.get(tid, []) if lo <= tt < hi and w is not None and w >= 0)
                                return c.most_common(1)[0][0] if c else None
                            births.append(dict(t=t, tid=trk["id"], rid=R["id"], d=round(d_, 2), now=_who.get(trk["id"]), r_now=_who.get(R["id"]),
                                               r_pre2=_maj(R["id"], t - 2.0, t), r_pre5=_maj(R["id"], t - 6.0, t - 2.0), r_rep=_maj(R["id"], R["rep_t"] - 1.0, R["rep_t"] + 0.6),
                                               since_rep=round(t - R["rep_t"], 1), r_age=round(t - R["born"], 1), inb=round(o["inb"], 1), r_inb=round(q["inb"], 1),
                                               r_v=round(float(np.hypot(*R["vel"])), 2), h=round(o["box"][3] - o["box"][1], 1), r_h=round(q["box"][3] - q["box"][1], 1),
                                               rng=round(o["r"], 1), s=round(o["s"], 2), r_s=round(q["s"], 2), now_rep=_who.get(trk["id"]) in reported))
                    if trk is None or trk["id"] not in _snap:
                        continue
                    sn = _snap[trk["id"]]
                    prev = next((w for tt, w in reversed(_xhist.get(trk["id"], [])) if w is not None), None)
                    now = _who.get(trk["id"])
                    if not sn["rep"] and not (now is not None and now in reported):
                        continue
                    fc = sn["xy"] + sn["vel"] * min(max(0.0, t - sn["t"]), A.N_COAST_S)
                    hd = float(np.hypot(*(o["xy"] - P.hole["xy"]))) if P.hole is not None else -1.0
                    joins.append(dict(t=t, tid=trk["id"], prev=prev, now=now, prev_in=prev in _inframe and prev != now,
                                      now_rep=now in reported, rep=sn["rep"], dt=round(t - sn["t"], 2),
                                      err=round(float(np.hypot(*(o["xy"] - fc))), 2), jump=round(float(np.hypot(*(o["xy"] - sn["xy"]))), 2),
                                      v=round(float(np.hypot(*sn["vel"])), 2), still=round(sn["still"], 2), span=round(sn["span"], 1),
                                      hole=round(hd, 1), inb=round(o["inb"], 1), r=round(o["r"], 1), s=round(o["s"], 2),
                                      h=round(o["box"][3] - o["box"][1], 1), hits=sn["hits"], age=round(t - sn["born"], 1),
                                      since_rep=None if sn["rep_t"] is None else round(t - sn["rep_t"], 1), nd=_nd,
                                      mix=None if sn["mix"] is None else round(t - sn["mix"], 1)))
            for _k, _w in _who.items():
                _xhist.setdefault(_k, []).append((t, _w))
        n_log = len(P.log)
        P._ledger(seen, t)
        for ev in P.log[n_log:]:
            if ev.get("what") != "again":
                continue
            o = next((q for q in seen if q["tr"] is not None and q["tr"]["id"] == ev["track"]), None)
            M = P.men[ev["man"]]
            best = max(labs_all, key=lambda l: iou(o["box"], l[2:6]), default=None) if o is not None else None
            fig = (best[0], int(best[1]), bool(best[6])) if best is not None and iou(o["box"], best[2:6]) >= 0.3 else None
            agains.append(dict(t=t, man=ev["man"], man_who=M.get("who"), fig=fig, p=round(o["p"], 2), hm=round(o["hm"], 2), r=round(o["r"], 1),
                               born_in=round(o["tr"]["born_in"], 1), inb=round(o["inb"], 1), entry=bool(o["tr"]["entry"]), age=round(t - o["tr"]["born"], 1),
                               gone=round(t - M.get("t_old", M["t"]), 1), d=round(float(np.hypot(*(o["xy"] - M.get("xy_old", M["xy"])))), 1),
                               hits=o["tr"]["hits"], rep_ago=round(t - M["rep_t"], 1)))
        NF.keep_heights(P, seen)
        if COUNTORACLE:
            A._RP_EXTRA = sum(1 for _m, _t0 in _ent.items() if _t0 <= t) - len(reported)
        P._choose(seen, t, float(fr["hag"]))
        if FEAT or MODEL:
            cand = [o for o in seen if o["tr"] is not None and not o["tr"]["reported"] and o["c"] == 0 and o.get("why") in NF.WHY]
            if cand:
                F = [NF.feats(P, A, o, seen, t) for o in cand]
                if FEAT:
                    for o, f in zip(cand, F):
                        best = max(labs_all, key=lambda l: iou(o["box"], l[2:6]), default=None)
                        ok = best is not None and iou(o["box"], best[2:6]) >= 0.5
                        lab = (1.0 if int(best[1]) not in reported else 0.0) if (ok and best[0] == "thief" and best[6]) else 2.0
                        feats_out.append([0.0, float(o["tr"]["id"]), (float(best[1]) if ok and best[0] == "thief" else -1.0), lab] + f)
                if MODEL and not P.queue:
                    sel = [(o, f) for o, f in zip(cand, F) if o["why"] in _MWHY]
                    if sel:
                        pr = _MDL.predict_proba(np.asarray([f for _o, f in sel]))[:, 1]
                        b = int(np.argmax(pr))
                        if pr[b] > _TAU:
                            o = sel[b][0]
                            o["proof"] = "model"
                            P.queue = [(P.frame_id, o)]
        if ROWS:
            for o in seen:
                tr = o["tr"]
                if tr is None:
                    continue
                best = max(labs_all, key=lambda l: iou(o["box"], l[2:6]), default=None)
                bi = iou(o["box"], best[2:6]) if best is not None else 0.0
                bt = max((l for l in labs_all if l[0] == "thief"), key=lambda l: iou(o["box"], l[2:6]), default=None)
                x0, y0, x1, y1 = o["box"]
                rec = tr["rec"]
                rows.append((0.0, t, o["c"], o["s"], o["other"], y1 - y0, x1 - x0, o["r"], o["hm"], o["inb"], o["in_lo"], o["in_hi"], tr["id"], tr["hits"],
                             tr["tall"], tr["sum_p"], tr["sum_d"], tr["best"], tr.get("near_sure", 0), t - tr["born"], float(tr["reported"]),
                             float(WHYS.index(str(o["why"])) if str(o["why"]) in WHYS else -1),
                             0.0 if (best is None or bi < 0.5) else (1.0 if best[0] == "thief" else 2.0),
                             float(best[1]) if (best is not None and bi >= 0.5 and best[0] == "thief") else -1.0,
                             float(best[6]) if (best is not None and bi >= 0.5) else 0.0, bi, float(tr["entry"]), tr["out_n"],
                             float(("lighthouse", "loop").index(fr["stage"]) if fr["stage"] in ("lighthouse", "loop") else 2),
                             float(best is not None and bi >= 0.5 and best[0] == "thief" and int(best[1]) in reported),
                             float(x0 < 3 or y0 < 3 or x1 > 637 or y1 > 509),
                             float(any(q is not o and iou(q["box"], o["box"]) > 0.15 for q in seen)), float(bool(o.get("mixed"))),
                             (x0 + x1) / 2.0, (y0 + y1) / 2.0, float(fr["hag"]),
                             sum(p_ for p_, _d in rec) / max(1, len(rec)), sum(d_ for _p, d_ in rec) / max(1, len(rec)),
                             float(("dark", "dim", "moon", "empty").index(cls)),
                             iou(o["box"], bt[2:6]) if bt is not None else 0.0, float(len(seen)), float(tr["lo_prev"])))
        labs_now = (truth.get(t) or {}).get("labs") or []
        if HELDLOG:
            tl_row = _tl.get(round(t))
            for o in seen:
                if o.get("why") != "held" or o["tr"] is None or o["c"] != 0:
                    continue
                best = max(labs_now, key=lambda l: iou(o["box"], l[2:6]), default=None)
                if best is None or best[0] != "thief" or not best[6] or iou(o["box"], best[2:6]) < 0.5:
                    continue
                if HELDALL:   # every held report-quality figure: is it truly a reported man? distance to the nearest unseen reported man
                    cands = [(float(np.hypot(*(o["xy"] - M["xy"]))), round(t - M["t"], 1), M) for M in P.men
                             if M["tid"] != o["tr"]["id"] and M["seen"] != P.frame_id]
                    if cands:
                        dm, gm, Mm = min(cands, key=lambda c: c[0])
                        heldall.append(dict(seed=str(seed), t=t, man=int(best[1]), rep=int(best[1]) in reported, dmin=round(dm, 1), gone=gm,
                                            nc=len(cands), r=round(float(o["r"]), 1), own=bool(o["tr"]["reported"]),
                                            Mwho=(Mm.get("who") or (None, None))[1]))
                if int(best[1]) in reported:
                    continue
                v = A.N_V_WALK if P._slow(o["tr"]) else A.N_V_RUN
                for M in P.men:
                    if M["tid"] == o["tr"]["id"] or M["seen"] == P.frame_id:
                        continue
                    d = float(np.hypot(*(o["xy"] - M["xy"])))
                    reach = A.N_REACH_M + A.N_REACH_R * o["r"] + v * max(0.0, t - M["t"])
                    if d > reach:
                        continue
                    mw = (M.get("who") or (None, None))[1]
                    true_d = None
                    if mw is not None and tl_row is not None and tl_row[2 + mw] is not None:
                        true_d = float(np.hypot(tl_row[2 + mw][0] - tl_row[2 + int(best[1])][0], tl_row[2 + mw][1] - tl_row[2 + int(best[1])][1]))
                    m_inpic = mw is not None and any(l2[0] == "thief" and int(l2[1]) == mw for l2 in labs_now)
                    heldlog.append(dict(t=t, man=int(best[1]), M=M["id"], M_who=mw, gone=round(t - M["t"], 1), d=round(d, 1), reach=round(reach, 1),
                                        v=v, true_d=None if true_d is None else round(true_d, 1), M_inpic=m_inpic,
                                        M_stage=None if (mw is None or tl_row is None or tl_row[2 + mw] is None) else tl_row[2 + mw][2]))
                    break
        for l in labs_now:
            if l[0] != "thief" or not l[6] or int(l[1]) in reported:
                continue
            k = int(l[1])
            w = whys.setdefault(k, collections.Counter())
            best = max(seen, key=lambda q: iou(q["box"], l[2:6]), default=None)
            if best is None or iou(best["box"], l[2:6]) < 0.5:
                w["not detected"] += 1
            elif best["c"] != 0:
                w["found as a dog"] += 1
            elif best["tr"] is not None and best["tr"]["reported"]:
                w["taken:again" if best["tr"].get("again") else "taken:track"] += 1
            else:
                w[str(best["why"] or "queued")] += 1
        if os.environ.get("RP_GATEORACLE", "0") == "1":  # bound: a perfect gate - each entrant reported at his first good frame within W s of coming in
            _W = float(os.environ.get("RP_GATE_W", "5"))
            for l in labs_now:
                if l[0] != "thief" or not l[6] or int(l[1]) in reported or (l[5] - l[3]) < 20:
                    continue
                _m = int(l[1])
                if _m not in _ent or not (_ent[_m] <= t <= _ent[_m] + _W):
                    continue
                best = max(seen, key=lambda q: iou(q["box"], l[2:6]), default=None)
                if best is None or best["c"] != 0 or best["tr"] is None or best["s"] < 0.8 or iou(best["box"], l[2:6]) < 0.5:
                    continue
                if any(o_ is best for _f, o_ in P.queue):
                    continue
                best["force"] = True
                P.queue.insert(0, (P.frame_id, best))
        if os.environ.get("RP_IDORACLE", "0") == "1":   # bound: perfect who-is-who; report any unreported threat's good detection
            P.queue = []
            for l in labs_now:
                if l[0] != "thief" or not l[6] or int(l[1]) in reported or (l[5] - l[3]) < float(os.environ.get("RP_IDO_PX", "20")):
                    continue
                best = max(seen, key=lambda q: iou(q["box"], l[2:6]), default=None)
                if best is None or best["c"] != 0 or best["tr"] is None or best["s"] < float(os.environ.get("RP_IDO_S", "0.8")) or iou(best["box"], l[2:6]) < 0.5:
                    continue
                best["force"] = True
                P.queue.append((P.frame_id, best))
        for _fid, o in P.queue[:2]:
            tr = o["tr"]
            if (tr["reported"] and not o.get("force")) or P.reports >= A.MAX_REPORTS:
                continue
            M = dict(id=len(P.men), t=t, xy=o["xy"].copy(), tid=tr["id"], seen=P.frame_id, rep_t=t)
            P.men.append(M)
            tr["reported"], tr["rep_t"], tr["man"] = True, t, M["id"]
            P.reports += 1
            labs = (truth.get(t) or {}).get("labs") or []
            best, bi = None, 0.5
            for l in labs:
                v = iou(o["box"], l[2:6])
                if v >= bi:
                    best, bi = l, v
            if best is None:
                verdict, who = "no_object", None
            elif best[0] != "thief":
                verdict, who = "wrong_class", None
            elif not best[6]:
                verdict, who = "not_threat", int(best[1])
            elif int(best[1]) in reported:
                verdict, who = "repeat", int(best[1])
            else:
                verdict, who = "valid", int(best[1])
                reported.add(who)
            M["who"] = (verdict, who)
            verdicts.append(dict(t=t, verdict=verdict, who=who, proof=o.get("proof"), stage=fr["stage"], s=round(o["s"], 2), r=round(o["r"], 1)))
    real_valid = sorted({q["who"]["thief"] for q in r["truth_reports"] if q["verdict"] == "valid" and q.get("who")})
    real_fa = [q["verdict"] for q in r["truth_reports"] if q["verdict"] != "valid"]
    return dict(seed=seed, d=d, cls=cls, threats=int(r["threats"]), valid=sorted(reported), fa=[v["verdict"] for v in verdicts if v["verdict"] != "valid"],
                verdicts=verdicts, real_valid=real_valid, real_fa=real_fa, agains=agains, rows=rows, feats=feats_out, heldlog=heldlog, heldall=heldall, xev=xev, joins=joins, births=births, xhist=({str(k): v for k, v in _xhist.items()} if XHIST else None),
                whys={str(k): dict(w) for k, w in whys.items() if k not in reported})


if __name__ == "__main__":
    import multiprocessing as mp
    with mp.Pool(procs) as pool:
        res = [x for x in pool.map(replay, sets, chunksize=4) if x is not None]
    if ROWS:
        allrows = []
        for i, x in enumerate(res):
            rr = np.asarray(x.pop("rows"), dtype=np.float64).reshape(-1, 42)
            rr[:, 0] = i
            allrows.append(rr)
        np.save(out + ".rows.npy", np.concatenate(allrows))
    else:
        for x in res:
            x.pop("rows", None)
    if FEAT:
        allf = []
        for i, x in enumerate(res):
            ff = np.asarray(x["feats"], dtype=np.float64).reshape(-1, 4 + len(NF.NAMES))
            ff[:, 0] = i
            allf.append(ff)
        np.save(out + ".feats.npy", np.concatenate(allf))
    for x in res:
        x.pop("feats", None)
    json.dump(res, open(out, "w"))
    def line(name, sel):
        if not sel:
            return
        men = sum(x["threats"] for x in sel)
        v = sum(len(x["valid"]) for x in sel); fa = sum(len(x["fa"]) for x in sel)
        rv = sum(len(x["real_valid"]) for x in sel); rfa = sum(len(x["real_fa"]) for x in sel)
        kinds = collections.Counter(k for x in sel for k in x["fa"])
        print(f"  {name:6s} flights {len(sel):4d} men {men:4d} | replay: missed {men - v:4d} FA {fa:3d} = {men - v + fa:4d} mistakes {dict(kinds)} | real flight: missed {men - rv:4d} FA {rfa:3d} = {men - rv + rfa:4d}")
    print(agent_dir, envs or "(defaults)")
    for c in ("dark", "dim", "moon", "empty"):
        line(c, [x for x in res if x["cls"] == c])
    line("ALL", res)
    main = collections.Counter(); frames = collections.Counter()
    for x in res:
        for k in range(x["threats"]):
            if k in x["valid"]:
                continue
            w = x["whys"].get(str(k))
            if not w:
                main["never in a thermal frame while inside"] += 1
                continue
            frames.update(w)
            big = {a: b for a, b in w.items() if a != "not detected"}
            main[max(big, key=big.get) if sum(big.values()) >= 4 else "seen but not detected"] += 1
    print("  missed men by their most frequent blocker:", dict(main.most_common()))
    same = sum(x["valid"] == x["real_valid"] and len(x["fa"]) == len(x["real_fa"]) for x in res)
    print(f"  flights where the replay gives the real flight's result: {same} of {len(res)}")
