import json, sys, random, collections, math
R = [json.loads(l) for l in open(sys.argv[1])]; W = [r for r in R if 'weights' in r]; R = [r for r in R if 'arm' in r]; ov = json.load(open(sys.argv[2]))
print('all-zero evaluator weights:', sum(not any(w['weights']) for w in W), 'of', len(W))
X = {(r['domain'], r['arm'], r['seed'], r['task_id']): r for r in R}
for d in dict.fromkeys(r['domain'] for r in R):
    print('\n' + d)
    for a in dict.fromkeys(r['arm'] for r in R if r['domain'] == d):
        q = [r for r in R if r['domain'] == d and r['arm'] == a]; s = {}
        for r in q: s[r['seed']] = r['disc']
        n = len(q); nov = [r for r in q if not ov[f"{d}|{r['seed']}|{r['task_id']}"]]
        print(f"  {a:18s} solved {sum(r['status']==1 for r in q)/n:6.1%} wrong {sum(r['status']==-1 for r in q)/n:6.1%} ops/task {(sum(r['search_ops'] for r in q)+sum(s.values()))/n:6.0f}  no-overlap solved {sum(r['status']==1 for r in nov)/len(nov):6.1%} (n={len(nov)})")
def sgn(v):
    w, l = sum(x > 1e-12 for x in v), sum(x < -1e-12 for x in v); n = w + l
    return w, l, min(1., 2 * sum(math.comb(n, i) for i in range(min(w, l) + 1)) / 2 ** n) if n else 1.
def con(d, a, b):
    f, s = collections.defaultdict(list), collections.defaultdict(list)
    for (dd, aa, se, t), r in X.items():
        if dd == d and aa == a: v = (r['status'] == 1) - (X[d, b, se, t]['status'] == 1); f[r['family']].append(v); s[se].append(v)
    A = [x for v in f.values() for x in v]; m = sum(A) / len(A); g = random.Random(7); k = list(f.values()); o = []
    for _ in range(5000): z = [g.choice(k) for _ in k]; o.append(sum(map(sum, z)) / sum(map(len, z)))
    o.sort(); return m, o[125], o[4874], sgn([sum(v) / len(v) for v in f.values()]), sgn([sum(v) for v in s.values()])
Z = [('T1', 'StrEditDSL', 'G3_IMPROVED_DISC', 'OE_EQ_G3'), ('T2', 'StrEditDSL', 'G5_COMPOUND', 'OE_EQ_G5'), ('T3', 'Grid2DDSL', 'G6_ZERO_SHOT', 'OE_EQ_G6'), ('T4', 'LogicCircDSL', 'G6_ZERO_SHOT', 'OE_EQ_G6')]
C = [con(*z[1:]) for z in Z]; od = sorted(range(4), key=lambda i: C[i][3][2]); hp = [0] * 4; mx = 0
for k, i in enumerate(od): mx = max(mx, min(1, C[i][3][2] * (4 - k))); hp[i] = mx
print('\nplanned tests')
for z, c, h in zip(Z, C, hp):
    v = 'SURVIVES' if c[0] >= .05 and h < .05 and c[1] > 0 else 'REVERSED' if c[2] < 0 else 'NOT SHOWN'
    print(f"  {z[0]} {z[1]} {z[2]} - {z[3]}: {c[0]:+.3f} [{c[1]:+.3f}, {c[2]:+.3f}] families {c[3][0]}W/{c[3][1]}L Holm p {h:.4f} | seeds {c[4][0]}W/{c[4][1]}L p {c[4][2]:.4g} => {v}")
print('descriptive')
for d, a, b in [('StrEditDSL', 'G3_IMPROVED_DISC', 'PLAIN_EQ_G3'), ('StrEditDSL', 'G5_COMPOUND', 'PLAIN_EQ_G5'), ('Grid2DDSL', 'G6_ZERO_SHOT', 'PLAIN_EQ_G6'), ('LogicCircDSL', 'G6_ZERO_SHOT', 'PLAIN_EQ_G6'),
    ('StrEditDSL', 'G5_COMPOUND', 'G3_IMPROVED_DISC'), ('LogicCircDSL', 'G6_ZERO_SHOT', 'G6_NO_META_EVAL'), ('Grid2DDSL', 'G6_ZERO_SHOT', 'G6_NO_META_EVAL'),
    ('StrEditDSL', 'G5_COMPOUND', 'HAND_EQ_G5'), ('Grid2DDSL', 'G6_ZERO_SHOT', 'HAND_EQ_G6'), ('LogicCircDSL', 'G6_ZERO_SHOT', 'HAND_EQ_G6')]:
    c = con(d, a, b); print(f"  {d} {a} - {b}: {c[0]:+.3f} [{c[1]:+.3f}, {c[2]:+.3f}] families {c[3][0]}W/{c[3][1]}L")
