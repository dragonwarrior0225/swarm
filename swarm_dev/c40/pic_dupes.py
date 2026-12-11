"""Pictures (day close-ups) in which two figures were both taken for the same reported man: who they truly were.
python3 c40/pic_dupes.py DIR.. [-v]"""
import json, glob, sys, collections, math
dirs = [a for a in sys.argv[1:] if not a.startswith('-')]; V = '-v' in sys.argv
C = collections.Counter(); rows = []; nf = 0; npic = 0
for d in dirs:
    for f in glob.glob(d + '/*.json'):
        j = json.load(open(f))
        if j.get('night') or not j.get('reads') or j['threats'] < 1: continue
        nf += 1
        # when each thief was first validly reported
        vt = {}
        for t in j['truth_reports']:
            w = t.get('who') or {}
            if t['verdict'] == 'valid' and isinstance(w, dict) and 'thief' in w: vt.setdefault(w['thief'], t['t'])
        men = []          # ledger man index -> true thief (or other) of its report
        byz = collections.defaultdict(list)
        for r in j['reads']:
            if r.get('by'): byz[r.get('main')].append(r)
        fired = False
        for r in j['reads']:
            if not r.get('by') and r.get('zi') is not None and isinstance(r.get('who'), int):
                k = r['who']
                c = next((x for x in r.get('cands') or [] if x[0] == k), None)
                dm = c[1] if c else None
                dup = [b for b in byz.get(r['zi'], []) if b.get('who') == k]
                if dup and k < len(men):
                    npic += 1
                    tk = men[k]                       # the thief ledger man k truly is
                    for b in dup:
                        db = (b.get('looks') or {}).get(str(k))
                        ta, tb = r.get('true'), b.get('true')
                        def state(t):
                            if not isinstance(t, int): return 'notthief'
                            if t == tk: return 'IS k'
                            if t in vt and vt[t] <= r['t']: return 'other reported'
                            return 'NEW (lost)' if t not in vt else 'NEW (valid later)'
                        sa, sb = state(ta), state(tb)
                        # position: who is nearer to k's last place
                        mxy = c[8] if c else None
                        da = math.hypot(r['xy'][0] - mxy[0], r['xy'][1] - mxy[1]) if mxy else None
                        dbp = math.hypot(b['xy'][0] - mxy[0], b['xy'][1] - mxy[1]) if mxy else None
                        C[('main ' + sa, 'by ' + sb)] += 1
                        rows.append(dict(seed=str(j['seed'])[:8], t=r['t'], k=k, sa=sa, sb=sb, dm=dm, db=db, da=da, dbp=dbp, why=r.get('why'), bwhy=b.get('why'),
                                         bwhole=b.get('whole'), bp=b.get('p'), pa=r.get('p'), b_inside=b.get('inside_by'), crew=j['threats'], psa=r.get('p_same'), psb=b.get('p_same')))
            if r.get('report'):
                men.append(r.get('true'))
print('flights', nf, 'pictures with two figures taken for the same man', npic)
for k, v in sorted(C.items(), key=lambda kv: -kv[1]): print(f'{v:4d} {k}')
# pick rules: loser = the one to be decided again without k
def ev(name, pick):
    g = l = z = n = 0
    for x in rows:
        who = pick(x)
        if who is None: continue
        n += 1
        s = x['sa'] if who == 'main' else x['sb']
        if s.startswith('NEW (lost)'): g += 1
        elif s.startswith('NEW (valid later)'): z += 1
        elif s == 'IS k' or s == 'other reported': l += 1
        else: l += 1
    print(f'{name}: fires {n} | loser truly new+lost {g} | new but valid later anyway {z} | loser is a reported man / not a thief (a report = FA) {l}')
ev('loser = worse look', lambda x: None if x['dm'] is None or x['db'] is None else ('main' if x['dm'] > x['db'] else 'by'))
ev('loser = farther from his last place', lambda x: None if x['da'] is None or x['dbp'] is None else ('main' if x['da'] > x['dbp'] else 'by'))
ev('loser = bystander always', lambda x: 'by')
ev('loser = main always', lambda x: 'main')
ev('worse look, both agree with place', lambda x: None if None in (x['dm'], x['db'], x['da'], x['dbp']) or ((x['dm'] > x['db']) != (x['da'] > x['dbp'])) else ('main' if x['dm'] > x['db'] else 'by'))
if V:
    for x in rows: print(x)
