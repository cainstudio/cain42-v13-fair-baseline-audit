#!/usr/bin/env python3
"""Dev-only pilot calibration on StrEditDSL seed=0 ONLY.
Never touches confirmatory seeds (101..120) or unfamiliar transfer domains (Grid2DDSL, LogicCircDSL).
"""
from __future__ import annotations

import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "engine"))
sys.path.insert(0, str(ROOT / "governor"))

from domains import STR_EDIT_DOMAIN
from mcpgate_guard import MCPGateV13Guard
from v13_rsi_engine import (
    MetaEvaluator,
    discover_algebraic_laws,
    evolve_meta_evaluator,
    hand_algebraic_knowledge,
    hand_macro_library,
    mine_flat_library,
    mine_improved_library,
    random_algebraic_knowledge,
    random_macro_library,
    random_meta_evaluator,
    synthesize_task,
)


def summarize(name: str, results, disc_ops: int = 0, disc_cpu: float = 0.0):
    n = len(results)
    solved = sum(1 for r in results if r.status == 1)
    wrong = sum(1 for r in results if r.status == -1)
    unans = sum(1 for r in results if r.status == 0)
    s_ops = sum(r.search_ops for r in results)
    s_cpu = sum(r.search_cpu_s for r in results)
    tot_ops = s_ops + disc_ops
    tot_cpu = s_cpu + disc_cpu
    print(
        f"  {name:24s} solved={solved:2d}/{n} ({100*solved/n:5.1f}%) "
        f"wrong={wrong:2d} unans={unans:2d} | search_ops={s_ops:7d} tot_ops={tot_ops:7d} "
        f"search_cpu={s_cpu:5.2f}s tot_cpu={tot_cpu:5.2f}s"
    )
    return solved, wrong, tot_ops, tot_cpu


def main() -> None:
    guard = MCPGateV13Guard(ROOT)
    guard.authorize_action(
        action="pilot_calibration",
        actor="CAIN42-V13-Pilot",
        scope="dev_only_StrEditDSL_seed0",
        auth_token="CAIN42-V13-AUTH:pilot_calibration:dev-seed0-001",
    )

    dom = STR_EDIT_DOMAIN
    learn, test_proc = dom.generate_procedural(seed=0, n_per_fam=2)
    test = test_proc + dom.hand_authored_tasks()
    print(f"StrEditDSL dev seed=0: learn={len(learn)}, test_proc={len(test_proc)}, total_test={len(test)}")

    alg = discover_algebraic_laws(dom)
    print(
        f"Discovered algebraic laws: pruned_unary={len(alg.pruned_unary_pairs)}, "
        f"inverses={alg.exact_inverses}, comm={alg.commutative_ops}, "
        f"ops={alg.discovery_ops}, cpu={alg.discovery_cpu_s:.4f}s"
    )

    for budget in (1500, 3000, 6000):
        print(f"\n=== Op Budget per task: {budget} ===")
        r_g0 = [synthesize_task(dom, t, budget, alg=None, lib=None, use_oe=False, use_inverses=False) for t in test]
        summarize("G0_PLAIN", r_g0)

        r_g0_oe = [synthesize_task(dom, t, budget, alg=None, lib=None, use_oe=True, use_inverses=False) for t in test]
        summarize("G0_OE_ONLY", r_g0_oe)

        r_g1 = [synthesize_task(dom, t, budget, alg=alg, lib=None, use_oe=True, use_inverses=False) for t in test]
        summarize("G1_ALG_PRUNE", r_g1, alg.discovery_ops, alg.discovery_cpu_s)

        lib_flat = mine_flat_library(dom, learn, budget, alg, max_k=8)
        r_g2 = [synthesize_task(dom, t, budget, alg=alg, lib=lib_flat, use_oe=True, use_inverses=False) for t in test]
        summarize("G2_FLAT_LIB", r_g2, alg.discovery_ops + lib_flat.discovery_ops, alg.discovery_cpu_s + lib_flat.discovery_cpu_s)

        lib_g3, r1_res = mine_improved_library(dom, learn, budget, alg, evaluator=None, prefix="m_g3")
        r_g3 = [synthesize_task(dom, t, budget, alg=alg, lib=lib_g3, use_oe=True, use_inverses=True) for t in test]
        summarize("G3_IMPROVED_DISC", r_g3, alg.discovery_ops + lib_g3.discovery_ops, alg.discovery_cpu_s + lib_g3.discovery_cpu_s)
        print(f"    G3 macros admitted: u={len(lib_g3.unary_macros)} b={len(lib_g3.binary_macros)} :: {list(lib_g3.unary_macros.values())[:3]}")

        ev_g4 = evolve_meta_evaluator(dom, learn, budget, alg, lib_g3, pool_limit=8, seed=0)
        r_g4 = [synthesize_task(dom, t, budget, alg=alg, lib=lib_g3, evaluator=ev_g4, use_oe=True, use_inverses=True) for t in test]
        g4_dops = alg.discovery_ops + lib_g3.discovery_ops + ev_g4.calibration_ops
        g4_dcpu = alg.discovery_cpu_s + lib_g3.discovery_cpu_s + ev_g4.calibration_cpu_s
        summarize("G4_META_EVAL", r_g4, g4_dops, g4_dcpu)
        print(f"    G4 evaluator provenance: {ev_g4.provenance}")

        lib_g5, _ = mine_improved_library(
            dom, learn, budget, alg, evaluator=ev_g4, base_lib=lib_g3,
            prev_results=r1_res, prefix="r2_g5", max_unary=2, max_binary=1,
        )
        r_g5 = [synthesize_task(dom, t, budget, alg=alg, lib=lib_g5, evaluator=ev_g4, use_oe=True, use_inverses=True) for t in test]
        g5_dops = alg.discovery_ops + lib_g5.discovery_ops + ev_g4.calibration_ops
        g5_dcpu = alg.discovery_cpu_s + lib_g5.discovery_cpu_s + ev_g4.calibration_cpu_s
        _, _, g5_tot_ops, _ = summarize("G5_COMPOUND", r_g5, g5_dops, g5_dcpu)
        print(f"    G5 macros total: u={len(lib_g5.unary_macros)} b={len(lib_g5.binary_macros)}")

        # Equal full-ledger compute control for G0!
        eq_budget = max(budget, int(g5_tot_ops / max(1, len(test))))
        r_g0_eq = [synthesize_task(dom, t, eq_budget, alg=None, lib=None, use_oe=False, use_inverses=False) for t in test]
        summarize(f"G0_EQ_LEDGER({eq_budget})", r_g0_eq)

        hand_alg = hand_algebraic_knowledge(dom)
        hand_lib = hand_macro_library(dom)
        hand_ev = MetaEvaluator(mode="hand_mdl", pool_limit=8)
        r_hand = [synthesize_task(dom, t, budget, alg=hand_alg, lib=hand_lib, evaluator=hand_ev, use_oe=True, use_inverses=True) for t in test]
        summarize("HAND_BASELINE", r_hand)

        rand_alg = random_algebraic_knowledge(dom, alg, seed=0)
        rand_lib = random_macro_library(dom, lib_g5, seed=0)
        rand_ev = random_meta_evaluator(seed=0, pool_limit=8)
        r_rand = [synthesize_task(dom, t, budget, alg=rand_alg, lib=rand_lib, evaluator=rand_ev, use_oe=True, use_inverses=False) for t in test]
        summarize("RANDOM_CTRL", r_rand)

    print("\nResource snapshot:", guard.resource_snapshot())


if __name__ == "__main__":
    main()
