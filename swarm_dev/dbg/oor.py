"""Reports made because every known man was skipped ("out of reach"): valid or repeat, and why each candidate was
skipped (apart = seen in the same frame apart from the track, gap = beyond his walking reach).  python dbg/oor.py DIR..."""
import json, glob, sys, collections
C = collections.Counter()
for d in sys.argv[1:]:
    for f in sorted(glob.glob(f'c40/{d}/*.json')):
        r = json.load(open(f))
        reps = [x for x in r['reads'] if x.get('report')]
        vs = r['verdicts']
        ledger = []
        for i, x in enumerate(reps):
            v = vs[i] if i < len(vs) else '?'
            if x.get('why') == 'out of reach':
                skipped = []
                for c in x.get('cands') or []:
                    same = c[0] < len(ledger) and ledger[c[0]] == x.get('true')
                    skipped.append(('SAME' if same else 'other', 'apart' if c[7] else '', 'gap %.1f' % c[9], 'd_all %s' % c[1], 'dist %.1f dt %.1f' % (c[2], c[3])))
                kind = 'apart' if any(c[7] for c in x['cands']) else 'gap'
                C[(v, kind, x.get('lg') == 1)] += 1
                if v == 'repeat':
                    print(d, r['seed'] % 100000, 'N' if r['night'] else 'D', v, 't', x['t'], 'lg', x.get('lg'), skipped)
            ledger.append(x.get('true'))
for k in sorted(C, key=str): print(k, C[k])
