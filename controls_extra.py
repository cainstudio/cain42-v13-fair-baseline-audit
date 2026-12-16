"""EXPLORATORY, added after the freeze. V13 gives its baseline the same per-task LIMIT as the learned arm's average spend, but the
baseline stops early on tasks it solves, so it spends less in total. This control matches the ACTUAL total operations per seed:
deduplicated search, nothing learned, with the largest common per-task limit whose total does not exceed the learned arm's ledger.
Each task is searched once up to 60,000 operations; first-fit search makes the result at any lower limit known exactly from that run.
Storage caps and depth limit are raised (EXTRA.diff) so that a larger limit can be used. usage: controls_extra.py planned.jsonl out.jsonl"""
import sys, json, collections
sys.path.insert(0, 'uncapped')
from domains import GRID_2D_DOMAIN, LOGIC_CIRC_DOMAIN, STR_EDIT_DOMAIN
from v13_rsi_engine import synthesize_task
D = {d.name: d for d in (STR_EDIT_DOMAIN, GRID_2D_DOMAIN, LOGIC_CIRC_DOMAIN)}
A = {('StrEditDSL', 'G3_IMPROVED_DISC'): 'G3', ('StrEditDSL', 'G5_COMPOUND'): 'G5', ('Grid2DDSL', 'G6_ZERO_SHOT'): 'G6', ('LogicCircDSL', 'G6_ZERO_SHOT'): 'G6'}
led = collections.Counter(); disc = {}
for l in open(sys.argv[1]):
    r = json.loads(l); k = (r.get('domain'), r.get('arm'))
    if k in A: q = (r['seed'], k[0], A[k]); led[q] += r['search_ops']; disc[q] = r['disc']
out = open(sys.argv[2], 'w'); memo = {}; MAX = 60000
for (s, dn, tag), v in sorted(led.items()):
    total = v + disc[s, dn, tag]; d = D[dn]
    if (s, dn) not in memo:
        T = d.generate_procedural(seed=s, n_per_fam=2)[1] + d.hand_authored_tasks()
        memo = {(s, dn): [(t, synthesize_task(d, t, op_budget=MAX, use_oe=True, use_inverses=False, max_cost=12)) for t in T]}
    R = memo[s, dn]; lo, hi = 1, MAX
    while lo < hi:
        m = (lo + hi + 1) // 2
        if sum(min(r.search_ops, m) for _, r in R) <= total: lo = m
        else: hi = m - 1
    for t, r in R:
        f = r.status != 0 and r.search_ops <= lo
        out.write(json.dumps(dict(seed=s, domain=dn, arm='OE_SPEND_' + tag, task_id=t.task_id, family=t.family, source=t.source, status=r.status if f else 0,
            expanded_ast=r.expanded_ast_str if f else None, search_ops=min(r.search_ops, lo), cpu=None, budget=lo, disc=0), separators=(',', ':')) + '\n')
