"""Wrong 'same man' holds (a close-up of thief A filed under ledger man M whose report was of thief B != A):
where B truly was at that moment, and whether B stood in the same picture. python3 c40/mate_hold_geo.py DIR.."""
import json, glob, sys, math, collections
C = collections.Counter(); rows = []
for d in sys.argv[1:]:
    for f in glob.glob(d + '/*.json'):
        j = json.load(open(f))
        if j.get('night') or not j.get('reads') or not j.get('timeline'): continue
        tl = {int(round(e[0])): e for e in j['timeline']}
        valid = {t['who']['thief'] for t in j['truth_reports'] if t['verdict'] == 'valid' and isinstance(t.get('who'), dict) and 'thief' in t['who']}
        men = []
        for r in j['reads']:
            w, a = r.get('who'), r.get('true')
            if isinstance(w, int) and isinstance(a, int) and w < len(men) and isinstance(men[w], int) and men[w] != a and r.get('p', 0) >= 0.6 and r.get('inside'):
                b = men[w]
                e = tl.get(int(round(r['t'])))
                bxy = None
                if e is not None and 2 + b < len(e) and e[2 + b] is not None:
                    bxy = e[2 + b][:2]
                dist = math.hypot(bxy[0] - r['true_xy'][0], bxy[1] - r['true_xy'][1]) if bxy and r.get('true_xy') else None
                inpic = any(l[0] == 'thief' and int(l[1]) == b for l in r.get('labs') or [])
                lost = a not in valid
                k = ('B in picture' if inpic else 'B not in picture', 'B<4m' if dist is not None and dist < 4 else 'B 4-16m' if dist is not None and dist < 16 else 'B>=16m' if dist is not None else 'B ?', 'A never valid' if lost else 'A valid later/earlier')
                C[k] += 1
                rows.append((k, j['seed'], r['t'], r.get('why'), round(r.get('p_same') or -1, 2), dist and round(dist, 1)))
            if r.get('report'):
                men.append(a)
for k, v in sorted(C.items(), key=lambda kv: -kv[1]): print(f'{v:4d} {k}')
if '-v' in sys.argv:
    for x in rows: print(x)
