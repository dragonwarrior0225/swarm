"""The identity calls that matched a man to another (wrong 'look' holds) vs right ones, with their candidates.
  python dbg/wrong_holds.py DIR..."""
import json, glob, sys, collections
rows = []
for d in sys.argv[1:]:
    for f in sorted(glob.glob(f'c40/{d}/*.json')):
        r = json.load(open(f))
        got = {q["who"]["thief"] for q in r["truth_reports"] if q["verdict"] == "valid" and q["who"]}
        ledger = []
        for x in r['reads']:
            if x.get('report'):
                ledger.append(x.get('true'))
            w = x.get('who')
            if isinstance(w, int) and x.get('why') == 'look' and w < len(ledger) and isinstance(x.get('true'), int):
                c = [q for q in x.get('cands') or [] if q[0] == w]
                if not c or len(c[0]) < 13:
                    continue
                c = c[0]
                right = ledger[w] == x['true']
                rows.append(dict(dir=d, seed=r['seed'] % 100000, night=r['night'], right=right, unrep=x['true'] not in got,
                                 d_all=c[1], dist=c[2], dt=c[3], d=c[11], p=c[12], t=x['t'], ncand=len(x['cands'])))
C = collections.Counter((('N' if q['night'] else 'D'), q['right'], q['unrep']) for q in rows)
print(C)
import numpy as np
for night in (False, True):
    for right in (True, False):
        s = [q for q in rows if q['night'] == night and q['right'] == right]
        if not s: continue
        a = np.array([[q['d_all'], q['dist'], q['dt'], q['d']] for q in s], dtype=float)
        print('N' if night else 'D', 'right' if right else 'WRONG', len(s), 'median d_all %.3f dist %.1f dt %.1f d %.3f' % tuple(np.median(a, 0)))
        if not right:
            for q in s:
                print('    ', q['d'], q['seed'], 'unrep' if q['unrep'] else 'rep', 'd_all', q['d_all'], 'dist', q['dist'], 'dt', q['dt'], 'd', q['d'], 'p', q['p'], 'n', q['ncand'])
# what share of right holds would a cut on d_all lose
for night in (False, True):
    for cut in (0.9, 1.0, 1.1, 1.2, 1.3):
        s = [q for q in rows if q['night'] == night]
        lose = sum(1 for q in s if q['right'] and q['d_all'] >= cut)
        fix = sum(1 for q in s if not q['right'] and q['d_all'] >= cut)
        fixu = sum(1 for q in s if not q['right'] and q['unrep'] and q['d_all'] >= cut)
        print('N' if night else 'D', 'cut d_all >=', cut, 'right lost', lose, 'wrong caught', fix, 'of which unreported man', fixu)
