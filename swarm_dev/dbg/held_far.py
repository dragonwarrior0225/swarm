"""Gathered looks on a held track that are far from the held man's looks (gather_d >= THR): per (seed, true man),
whether the man was another than the held one, and whether he was reported.  python dbg/held_far.py THR DIR..."""
import json, glob, sys, collections
thr = float(sys.argv[1])
C = collections.Counter()
for d in sys.argv[2:]:
    for f in sorted(glob.glob(f'c40/{d}/*.json')):
        r = json.load(open(f))
        got = {q["who"]["thief"] for q in r["truth_reports"] if q["verdict"] == "valid" and q["who"]}
        ledger, held, men = [], {}, collections.defaultdict(list)
        for x in r['reads']:
            if x.get('report'):
                ledger.append(x.get('true')); held[x['track']] = len(ledger) - 1
            elif isinstance(x.get('who'), int):
                held[x['track']] = x['who']
            gd = x.get('gather_d')
            if gd is None or gd < thr:
                continue
            man = held.get(x['track'])
            tm = ledger[man] if man is not None and man < len(ledger) else '?'
            men[(x.get('true'), tm)].append((x['t'], gd, round(x.get('p') or 0, 2)))
        for (t, tm), ev in men.items():
            kind = 'same' if t == tm else ('other-unrep' if isinstance(t, int) and t not in got else
                                           'other-rep' if isinstance(t, int) else str(t))
            C[('N' if r['night'] else 'D', kind)] += 1
            if kind == 'other-unrep':
                print(d, r['seed'] % 100000, 'N' if r['night'] else 'D', 'man', t, 'held as', tm, ev[:4])
for k in sorted(C): print(k, C[k])
