"""Oracle bound read-out (dev only): v260 with deaf thieves (v260d), with true who-is-who decisions (v260o), with both (v260od),
against the v260 dev flights (c40/dd1_v260). Seeds: c40/oracle_seeds.json = every dev seed with a v260 mistake + clean controls.
Estimate per crew = (mistakes on the mistake seeds, scaled to all of them) + (rate on clean controls x clean population), then
per 2000 = 400 x sum of crew weight x per-seed mean. Partial reads are fine (bounds, not a ship test).
  python3 c40/read_orc.py"""
import json, os, math
W = {1: .45, 2: .35, 3: .13, 4: .05, 5: .02}
S = json.load(open('c40/oracle_seeds.json'))
pop = {int(k): v for k, v in S['population'].items()}; cpop = {int(k): v for k, v in S['clean_population'].items()}
bad = {s: (k, m) for s, k, m in S['bad']}; ctl = {s: k for s, k in S['controls']}


def load(d, s):
    p = f'{d}/{s}.json'
    if not os.path.exists(p) or os.path.getsize(p) == 0:
        return None
    try:
        return json.load(open(p))
    except Exception:
        return None


base_tot = 400 * sum(W[k] * sum(m for s, (kk, m) in bad.items() if kk == k) / pop[k] for k in W)
print(f'base v260 on the dev flights: {base_tot:.1f} per 2000 ({sum(m for _, m in bad.values())} mistakes on {sum(pop.values())} flights)')
for arm in ('v260d', 'v260o', 'v260od'):
    d = f'c40/orc_{arm}'
    est, var, nb, nc, mb, mc, bm, miss, fa, bad_ok = 0.0, 0.0, 0, 0, 0, 0, 0, 0, 0, True
    notes = []
    for k in W:
        fb = [(s, load(d, s)) for s, (kk, _) in bad.items() if kk == k]; fb = [(s, j) for s, j in fb if j is not None]
        fc = [(s, load(d, s)) for s, kk in ctl.items() if kk == k]; fc = [(s, j) for s, j in fc if j is not None]
        n_bad = sum(1 for kk, _ in bad.values() if kk == k)
        xb = [j['missed'] + j['fa'] for _, j in fb]; xc = [j['missed'] + j['fa'] for _, j in fc]
        nb += len(fb); nc += len(fc); mb += sum(xb); mc += sum(xc)
        bm += sum(bad[s][1] for s, _ in fb)
        miss += sum(j['missed'] for _, j in fb + fc); fa += sum(j['fa'] for _, j in fb + fc)
        if not fb and n_bad:
            bad_ok = False
        part_b = (sum(xb) / len(fb) * n_bad) if fb else 0.0
        rate_c = (sum(xc) / len(fc)) if fc else 0.0
        mean_k = (part_b + rate_c * cpop[k]) / pop[k]
        est += 400 * W[k] * mean_k
        vb = (n_bad ** 2) * (sum((x - sum(xb) / len(fb)) ** 2 for x in xb) / max(1, len(fb) - 1)) / len(fb) if len(fb) > 1 else 0.0
        vc = (cpop[k] ** 2) * (sum((x - rate_c) ** 2 for x in xc) / max(1, len(fc) - 1)) / len(fc) if len(fc) > 1 else 0.0
        var += (400 * W[k] / pop[k]) ** 2 * (vb + vc)
        notes.append(f'crew {k}: bad {sum(xb)}/{sum(bad[s][1] for s, _ in fb)} on {len(fb)}/{n_bad}, clean {sum(xc)} on {len(fc)}')
    lands = [j for a in (bad, ctl) for s in a for j in [load(d, s)] if j is not None]
    orc = [j.get('oracle') or {} for j in lands]
    print(f'\n== {arm}: mistake seeds flown {nb}/{len(bad)}: {bm} -> {mb} mistakes | clean controls flown {nc}/{len(ctl)}: {mc} new mistakes'
          f' | missed {miss} FA {fa}')
    print(f'   estimate {est:.1f} +- {math.sqrt(var):.1f} per 2000 (base {base_tot:.1f})' + ('' if bad_ok else '  [some crews have no mistake seed flown yet]'))
    print('   ' + ' | '.join(notes))
    if lands:
        print(f'   landed {sum(1 for j in lands if j.get("landed"))}/{len(lands)} | coverage mean {sum(j.get("coverage", 0) for j in lands) / len(lands):.3f}'
              f' | act_errors {sum(int(j.get("act_errors") or 0) for j in lands)} | oracle calls {sum(o.get("calls", 0) for o in orc)}'
              f' overrides {sum(o.get("overrides", 0) for o in orc)} unlabels {sum(o.get("unlabels", 0) for o in orc)} | deaf flights {sum(1 for o in orc if o.get("deaf"))}')
