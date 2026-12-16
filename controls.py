"""Reruns V13's key arms with the missing controls. Imports the hash-checked frozen engine; changes nothing in it."""
import sys, json, gc
sys.path.insert(0, 'frozen_copy/engine')
from domains import GRID_2D_DOMAIN, LOGIC_CIRC_DOMAIN, STR_EDIT_DOMAIN
from v13_rsi_engine import *
B, PL = 3000, 8
lo, hi, out = int(sys.argv[1]), int(sys.argv[2]), open(sys.argv[3], 'w')
def arm(dom, name, seed, T, b, alg, lib, ev, oe, inv, disc):
    used = 0
    for t in T:
        r = synthesize_task(dom, t, op_budget=b, alg=alg, lib=lib, evaluator=ev, use_oe=oe, use_inverses=inv)
        used += r.search_ops
        out.write(json.dumps(dict(seed=seed, domain=dom.name, arm=name, task_id=t.task_id, family=t.family, source=t.source, status=r.status,
            expanded_ast=r.expanded_ast_str, search_ops=r.search_ops, cpu=round(r.search_cpu_s, 6), budget=b, disc=disc), separators=(',', ':')) + '\n')
    return used + disc
def eq(dom, tag, seed, T, total):
    b = max(B, int(round(total / max(1, len(T)))))
    arm(dom, 'PLAIN_EQ_' + tag, seed, T, b, None, None, None, False, False, 0)
    arm(dom, 'OE_EQ_' + tag, seed, T, b, None, None, None, True, False, 0)
    arm(dom, 'HAND_EQ_' + tag, seed, T, b, hand_algebraic_knowledge(dom), hand_macro_library(dom), MetaEvaluator(mode='hand_mdl', pool_limit=PL, adaptive_pool=True), True, True, 0)
for seed in range(lo, hi + 1):
    dom = STR_EDIT_DOMAIN; L, T = dom.generate_procedural(seed=seed, n_per_fam=2); T = T + dom.hand_authored_tasks()
    arm(dom, 'G0_OE_ONLY', seed, T, B, None, None, None, True, False, 0)
    alg = discover_algebraic_laws(dom)
    l3, r1 = mine_improved_library(dom, L, B, alg, evaluator=None, prefix='m_g3', max_unary=3, max_binary=2, use_inverses=True)
    eq(dom, 'G3', seed, T, arm(dom, 'G3_IMPROVED_DISC', seed, T, B, alg, l3, None, True, True, alg.discovery_ops + l3.discovery_ops))
    ev = evolve_meta_evaluator(dom, L, B, alg, l3, pool_limit=PL, seed=seed)
    l5, _ = mine_improved_library(dom, L, B, alg, evaluator=ev, base_lib=l3, prev_results=r1, prefix='r2_g5', max_unary=2, max_binary=1, use_inverses=True)
    eq(dom, 'G5', seed, T, arm(dom, 'G5_COMPOUND', seed, T, B, alg, l5, ev, True, True, alg.discovery_ops + l5.discovery_ops + ev.calibration_ops))
    out.write(json.dumps(dict(weights=ev.weights, seed=seed)) + '\n')
    for dom in (GRID_2D_DOMAIN, LOGIC_CIRC_DOMAIN):
        L, T = dom.generate_procedural(seed=seed, n_per_fam=2); T = T + dom.hand_authored_tasks()
        arm(dom, 'G0_OE_ONLY', seed, T, B, None, None, None, True, False, 0)
        alg = discover_algebraic_laws(dom); fe = MetaEvaluator(mode='evolved', weights=list(ev.weights), pool_limit=PL, adaptive_pool=True)
        a, r1 = mine_improved_library(dom, L, B, alg, evaluator=None, prefix='m_g6r1', max_unary=3, max_binary=2, use_inverses=True)
        l6, _ = mine_improved_library(dom, L, B, alg, evaluator=fe, base_lib=a, prev_results=r1, prefix='r2_g6', max_unary=2, max_binary=1, use_inverses=True)
        d = alg.discovery_ops + l6.discovery_ops
        arm(dom, 'G6_NO_META_EVAL', seed, T, B, alg, l6, None, True, True, d)
        eq(dom, 'G6', seed, T, arm(dom, 'G6_ZERO_SHOT', seed, T, B, alg, l6, fe, True, True, d))
    out.flush(); gc.collect(); print(seed, flush=True)
