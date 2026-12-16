"""Exploratory: learned arm against deduplicated search with the same ACTUAL total operations. Same statistics as the planned tests, no verdicts."""
import json, sys, random, collections, math
X = {}
for f in sys.argv[1:3]:
    for l in open(f):
        r = json.loads(l)
        if 'arm' in r: X[r['domain'], r['arm'], r['seed'], r['task_id']] = r
def tot(d, a):
    s = {}; t = 0
    for (dd, aa, se, _), r in X.items():
        if dd == d and aa == a: t += r['search_ops']; s[se] = r['disc']
    return t + sum(s.values())
for d, a, b in [('StrEditDSL', 'G3_IMPROVED_DISC', 'OE_SPEND_G3'), ('StrEditDSL', 'G5_COMPOUND', 'OE_SPEND_G5'), ('Grid2DDSL', 'G6_ZERO_SHOT', 'OE_SPEND_G6'), ('LogicCircDSL', 'G6_ZERO_SHOT', 'OE_SPEND_G6')]:
    f = collections.defaultdict(list); n = ra = rb = 0
    for (dd, aa, se, t), r in X.items():
        if dd == d and aa == a: x = r['status'] == 1; y = X[d, b, se, t]['status'] == 1; f[r['family']].append(x - y); n += 1; ra += x; rb += y
    g = random.Random(7); k = list(f.values()); o = []
    for _ in range(5000): z = [g.choice(k) for _ in k]; o.append(sum(map(sum, z)) / sum(map(len, z)))
    o.sort(); v = [sum(q) / len(q) for q in k]; w, l = sum(q > 1e-12 for q in v), sum(q < -1e-12 for q in v)
    p = min(1., 2 * sum(math.comb(w + l, i) for i in range(min(w, l) + 1)) / 2 ** (w + l)) if w + l else 1.
    print(f'{d} {a} {ra/n:.1%} - {b} {rb/n:.1%}: {(ra-rb)/n:+.3f} [{o[125]:+.3f}, {o[4874]:+.3f}] families {w}W/{l}L p {p:.3f} (uncorrected) | total operations learned/control {tot(d,a)/tot(d,b):.3f}')
