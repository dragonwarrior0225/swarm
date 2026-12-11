"""Holds of one kind (reads with KEY set, e.g. qwait, partial, deferred) by ground range: bad boxes stopped vs men never validly reported.
python3 c40/gate_range.py KEY DIR.."""
import json, glob, sys, math
KEY = sys.argv[1]; sys.argv = sys.argv[1:]
rows = []
for d in sys.argv[1:]:
    for f in glob.glob(d + '/*.json'):
        j = json.load(open(f))
        if j.get('night') or not j.get('reads'): continue
        hear = j.get('hear') or {}
        valid_men = {t['who']['thief'] for t in j['truth_reports'] if t['verdict'] == 'valid' and isinstance(t.get('who'), dict) and 'thief' in t['who']}
        seen_ep = set()
        for r in j['reads']:
            if not r.get(KEY): continue
            rng = math.hypot(r['xy'][0] - r['drone'][0], r['xy'][1] - r['drone'][1])
            m = r.get('true')
            ep = (m, r.get('track'))
            first = ep not in seen_ep; seen_ep.add(ep)
            h = hear.get(str(m)) if isinstance(hear, dict) else None
            fh = None
            if isinstance(h, dict) and isinstance(h.get('first_hear'), dict):
                fh = h['first_hear'].get('t')
            rows.append(dict(rng=rng, iou=r.get('iou') or 0.0, man=m if isinstance(m, int) else None, got=(m in valid_men) if isinstance(m, int) else None, first=first,
                             heard_before=(fh is not None and fh <= r['t']), react=((h or {}).get('first_hear') or {}).get('reaction')))
print('gate holds', len(rows), '| first hold of an episode', sum(r['first'] for r in rows), '| not a thief', sum(r['man'] is None for r in rows))
for lo, hi in [(0, 15), (15, 25), (25, 35), (35, 50), (50, 400)]:
    rs = [r for r in rows if r['first'] and lo <= r['rng'] < hi]
    th = [r for r in rs if r['man'] is not None]
    print(f'range {lo:3d}-{hi:3d}: first holds {len(rs):4d} | thieves {len(th):4d}: bad box {sum(r["iou"] < 0.5 for r in th):3d}, '
          f'never valid {sum(not r["got"] for r in th):3d} (good box {sum((not r["got"]) and r["iou"] >= 0.5 for r in th):3d}), heard already {sum(r["heard_before"] for r in th):3d} | not thief {len(rs) - len(th)}')
