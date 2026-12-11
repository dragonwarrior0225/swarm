"""Quick paired comparison of a smoke dir against a base dir (same seeds): mistakes by crew, verdicts, landing, coverage."""
import json, os, sys
cand, base = sys.argv[1], sys.argv[2]
rows = []
for f in sorted(os.listdir(cand)):
    if not f.endswith('.json'):
        continue
    c = json.load(open(os.path.join(cand, f)))
    bp = os.path.join(base, f)
    if not os.path.exists(bp):
        continue
    b = json.load(open(bp))
    rows.append((min(int(c['threats']), 5), c, b))
print(f'{len(rows)} paired flights')
tot = {}
for k in range(1, 6):
    rs = [r for r in rows if r[0] == k]
    if not rs:
        continue
    cm = sum(r[1]['missed'] for r in rs); cf = sum(r[1]['fa'] for r in rs)
    bm = sum(r[2]['missed'] for r in rs); bf = sum(r[2]['fa'] for r in rs)
    print(f'crew {k}: n {len(rs):3d} | base {bm:3d} missed + {bf:3d} FA | cand {cm:3d} + {cf:3d}')
from collections import Counter
cv, bv = Counter(), Counter()
for _, c, b in rows:
    cv.update(c.get('verdicts') or {}); bv.update(b.get('verdicts') or {})
print('cand verdicts', dict(cv)); print('base verdicts', dict(bv))
print('cand not landed', sum(1 for _, c, _ in rows if not c.get('landed')), '| cand coverage min',
      min((c.get('coverage', 0) for _, c, _ in rows), default=None), '| act_errors',
      sum(int(c.get('act_errors') or 0) for _, c, _ in rows))
print('cand mistakes', sum(c['missed'] + c['fa'] for _, c, _ in rows), 'base', sum(b['missed'] + b['fa'] for _, c, b in rows))
