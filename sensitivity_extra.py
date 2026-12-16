"""Exploratory: repeats the same-total-operations comparison WITHOUT charging V13 for its learning operations (the most favourable accounting for V13).
First-fit search makes results at any lower limit exactly known from the saved rows. usage: sensitivity_extra.py fresh.jsonl extra.jsonl"""
import json, sys, collections, random, math
A = [('StrEditDSL','G3_IMPROVED_DISC','OE_SPEND_G3'),('StrEditDSL','G5_COMPOUND','OE_SPEND_G5'),('Grid2DDSL','G6_ZERO_SHOT','OE_SPEND_G6'),('LogicCircDSL','G6_ZERO_SHOT','OE_SPEND_G6')]
X = collections.defaultdict(dict)
for p in sys.argv[1:3]:
    for l in open(p):
        r = json.loads(l)
        if 'arm' in r: X[r['domain'], r['arm'], r['seed']][r['task_id']] = r
for d, a, b in A:
    F = collections.defaultdict(list); ra = rb = n = ops = disc = 0; full = []; red = []
    for s in sorted(q[2] for q in X if q[:2] == (d, a)):
        L, C = X[d, a, s], X[d, b, s]; t = sum(r['search_ops'] for r in L.values()); ds = next(iter(L.values()))['disc']; ops += t; disc += ds
        hi = next(iter(C.values()))['budget']; full.append(hi); lo = 1
        while lo < hi:
            m = (lo + hi + 1) // 2
            if sum(min(r['search_ops'], m) for r in C.values()) <= t: lo = m
            else: hi = m - 1
        red.append(lo)
        for k, r in L.items():
            c = C[k]; x = r['status'] == 1; y = c['status'] == 1 and c['search_ops'] <= lo; F[r['family']].append(x - y); ra += x; rb += y; n += 1
    g = random.Random(7); k = list(F.values()); o = []
    for _ in range(5000): z = [g.choice(k) for _ in k]; o.append(sum(map(sum, z)) / sum(map(len, z)))
    o.sort(); v = [sum(q) / len(q) for q in k]; w, l = sum(q > 1e-12 for q in v), sum(q < -1e-12 for q in v)
    p = min(1., 2 * sum(math.comb(w + l, i) for i in range(min(w, l) + 1)) / 2 ** (w + l)) if w + l else 1.
    print(f'{d} {a}: learning is {disc/(ops+disc):.0%} of V13 operations; control limit {sum(full)/len(full):.0f} with it, {sum(red)/len(red):.0f} without; without it {ra/n:.1%} - {rb/n:.1%} = {(ra-rb)/n:+.3f} [{o[125]:+.3f}, {o[4874]:+.3f}] {w}W/{l}L p {p:.3f} (uncorrected)')
