"""Separately written interpreter for the three V13 languages. Usage: rescore.py rows.jsonl
Task inputs come from V13's frozen generator; every expected output is recomputed here from the reference program."""
import sys, json, re
sys.path.insert(0, 'frozen_copy/engine')
import domains as D
def tk(s): return [t for t in re.split(r'[\s,;:_\-/|@]+', s) if t]
def ws(s, r): return re.sub(r'\s+', r, s.strip())
def keep(f): return lambda s: ''.join(filter(f, s))
def nth(i): return lambda s: (tk(s) or [''])[i]
J = lambda m: lambda a, b: (a + m + b)[:80] if len(a) + len(b) > 80 else a + m + b
S = dict(trim=str.strip, lower=str.lower, upper=str.upper, rev=lambda s: ''.join(reversed(s)), swapcase=str.swapcase, cap=str.capitalize,
  collapse_ws=lambda s: ws(s, ' '), digits=keep(str.isdigit), alpha=keep(str.isalpha), alnum=keep(str.isalnum),
  strip_punct=lambda s: re.sub(r'[^A-Za-z0-9\s]', ' ', s), first_tok=nth(0), last_tok=nth(-1), drop_first_tok=lambda s: ' '.join(tk(s)[1:]),
  to_dash=lambda s: ws(s, '-'), to_under=lambda s: ws(s, '_'), init_char=lambda s: s.strip()[:1], tail_char=lambda s: s[1:],
  join_u=J('_'), join_d=J('-'), join_s=J(' '), cat=J(''))
T = lambda g: tuple(zip(*g)); H = lambda g: tuple(r[::-1] for r in g); V = lambda g: g[::-1]
def cells(g): return [(r, c) for r, R in enumerate(g) for c, v in enumerate(R) if v]
def box(g): p = cells(g); R = [r for r, _ in p]; C = [c for _, c in p]; return min(R), max(R), min(C), max(C)
def mode(g): v = [x for R in g for x in R if x]; return max(set(v), key=v.count) if v else 1
def mp(g, f): return tuple(tuple(f(r, c, v) for c, v in enumerate(R)) for r, R in enumerate(g))
def crop(g):
    if not cells(g): return g
    a, b, c, d = box(g); return tuple(R[c:d + 1] for R in g[a:b + 1])
def left(g): return tuple(tuple([v for v in R if v] + [0] * R.count(0)) for R in g)
def fill(g):
    if not cells(g): return g
    a, b, c, d = box(g); m = mode(g); return mp(g, lambda r, k, v: v or (m if a <= r <= b and c <= k <= d else 0))
def outline(g):
    P = set(cells(g)); return mp(g, lambda r, c, v: 0 if {(r-1, c), (r+1, c), (r, c-1), (r, c+1)} <= P else v)
def big(g):
    todo, best = cells(g), set(); seen = set()
    for p in todo:
        if p in seen: continue
        comp, fr = {p}, [p]
        while fr:
            r, c = fr.pop()
            for q in ((r-1, c), (r+1, c), (r, c-1), (r, c+1)):
                if q in set(todo) and q not in comp: comp.add(q); fr.append(q)
        seen |= comp
        if len(comp) > len(best): best = comp
    return mp(g, lambda r, c, v: v if (r, c) in best else 0)
def two(f): return lambda a, b: a if (len(a), len(a[0])) != (len(b), len(b[0])) else tuple(tuple(map(f, x, y)) for x, y in zip(a, b))
G = dict(rot90=lambda g: T(V(g)), rot180=lambda g: H(V(g)), rot270=lambda g: V(T(g)), flip_h=H, flip_v=V, transpose=T, anti_tr=lambda g: T(H(V(g))),
  crop_nz=crop, invert_nz=lambda g: (lambda m: mp(g, lambda r, c, v: 0 if v else m))(mode(g)), grav_left=left,
  grav_down=lambda g: T(tuple(tuple([0] * R.count(0) + [v for v in R if v]) for R in T(g))),
  fill_bbox=fill, outline_nz=outline, recolor1=lambda g: mp(g, lambda r, c, v: int(v != 0)), largest_cc=big, shift_r=lambda g: tuple(R[-1:] + R[:-1] for R in g),
  overlay=two(lambda x, y: x or y), xor_nz=two(lambda x, y: 0 if x and y else x or y), mask_nz=two(lambda x, y: x if y else 0))
L = dict(NOT=lambda x: int(not x), AND=lambda x, y: int(x and y), OR=lambda x, y: int(x or y), XOR=lambda x, y: int(x != y), NAND=lambda x, y: int(not (x and y)),
  NOR=lambda x, y: int(not (x or y)), IMP=lambda x, y: int(y or not x))
P = dict(has_digit=lambda x: any(map(str.isdigit, x)), has_at=lambda x: '@' in x, has_dash=lambda x: '-' in x, has_slash=lambda x: '/' in x,
  starts_upper=lambda x: x.strip()[:1].isupper(), len_gt_8=lambda x: len(x.strip()) > 8, is_square=lambda g: len(g) == len(g[0]),
  has_c2=lambda g: 2 in sum(g, ()), has_c3=lambda g: 3 in sum(g, ()), dense_half=lambda g: 2 * len(cells(g)) >= len(g) * len(g[0]), wide=lambda g: len(g[0]) > len(g))
F = {'StrEditDSL': S, 'Grid2DDSL': G, 'LogicCircDSL': L}
def parse(s):
    st = [[]]
    for t in re.findall(r'[()]|[^\s()]+', s):
        if t == '(': st.append([])
        elif t == ')': x = st.pop(); st[-1].append(x)
        else: st[-1].append(t)
    return st[0][0]
def run(f, n, e):
    if isinstance(n, str): return e[n]
    if n[0] == 'if': return run(f, n[2] if P[n[1]](e['x']) else n[3], e)
    return f[n[0]](*[run(f, c, e) for c in n[1:]])
if __name__ == '__main__':
    doms = {'StrEditDSL': D.STR_EDIT_DOMAIN, 'Grid2DDSL': D.GRID_2D_DOMAIN, 'LogicCircDSL': D.LOGIC_CIRC_DOMAIN}; C = {}; n = bad = lab = 0; ov = {}
    def tasks(d, s):
        global lab
        if (d, s) not in C:
            X, Y = doms[d].generate_procedural(seed=s, n_per_fam=2); Y = Y + doms[d].hand_authored_tasks(); known = {t.ref_program for t in X}; m = {}
            for t in Y:
                q = parse(t.ref_program); pr = [(e, run(F[d], q, e)) for e, _ in t.train + t.hidden]
                lab += sum(a[1] != b[1] for a, b in zip(pr, t.train + t.hidden)); m[t.task_id] = (pr, len(t.train)); ov[f'{d}|{s}|{t.task_id}'] = t.ref_program in known
            C[d, s] = m
        return C[d, s]
    for l in open(sys.argv[1]):
        r = json.loads(l)
        if 'arm' not in r: continue
        pr, _ = tasks(r['domain'], r['seed'])[r['task_id']]; p = r['expanded_ast']; n += 1
        mine = 0 if not p else 1 if all(run(F[r['domain']], parse(p), e) == y for e, y in pr) else -1
        bad += mine != r['status']
    json.dump(ov, open(sys.argv[2], 'w'))
    print(dict(rows=n, verdict_mismatches=bad, label_mismatches=lab, learn_test_same_program={d: f"{sum(v for k, v in ov.items() if k.startswith(d))}/{sum(k.startswith(d) for k in ov)}" for d in doms}))
