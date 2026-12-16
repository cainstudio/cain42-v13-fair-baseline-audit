#!/usr/bin/env python3
"""CAIN-42 Superorganism V13 — Frozen 20-Seed, 3-Domain Confirmatory Runner.

Executes seeds 101..120 across:
  1. StrEditDSL (12 arms x 54 test tasks x 20 seeds = 12,960 evals)
  2. Grid2DDSL  (8 arms x 44 test tasks x 20 seeds = 7,040 evals) [ZERO-SHOT TRANSFER]
  3. LogicCircDSL (8 arms x 44 test tasks x 20 seeds = 7,040 evals) [ZERO-SHOT TRANSFER]

Writes complete raw per-task JSONL ledgers, per-seed discovery provenance, and
SHA-256 checkpoints under MCPGateV13Guard resource enforcement.
"""
from __future__ import annotations

import gc
import json
import os
import platform
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "engine"))
sys.path.insert(0, str(ROOT / "governor"))

from domains import GRID_2D_DOMAIN, LOGIC_CIRC_DOMAIN, STR_EDIT_DOMAIN, DomainSpec, Task
from mcpgate_guard import MCPGateV13Guard
from v13_rsi_engine import (
    AlgebraicKnowledge,
    MacroLibrary,
    MetaEvaluator,
    TaskResult,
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

SEEDS = list(range(101, 121))
OP_BUDGET = 3000
POOL_LIMIT = 8


def _eval_arm(
    dom: DomainSpec,
    arm: str,
    seed: int,
    tasks: list[Task],
    op_budget: int,
    alg: AlgebraicKnowledge | None,
    lib: MacroLibrary | None,
    evaluator: MetaEvaluator | None,
    use_oe: bool,
    use_inverses: bool,
    disc_ops: int,
    disc_cpu_s: float,
    raw_fh,
) -> dict[str, Any]:
    results: list[TaskResult] = []
    for t in tasks:
        r = synthesize_task(
            dom, t, op_budget=op_budget, alg=alg, lib=lib,
            evaluator=evaluator, use_oe=use_oe, use_inverses=use_inverses,
        )
        results.append(r)
        rec = {
            "seed": seed,
            "domain": dom.name,
            "arm": arm,
            "task_id": r.task_id,
            "family": r.family,
            "source": r.source,
            "status": r.status,
            "train_ok": r.train_ok,
            "hidden_ok": r.hidden_ok,
            "program": r.program_str,
            "expanded_ast": r.expanded_ast_str,
            "search_ops": r.search_ops,
            "search_cpu_s": round(r.search_cpu_s, 6),
            "pool_size": r.pool_size,
            "used_inverse": r.used_inverse,
            "used_macro": r.used_macro,
        }
        raw_fh.write(json.dumps(rec, separators=(",", ":")) + "\n")

    n = len(results)
    solved = sum(1 for r in results if r.status == 1)
    wrong = sum(1 for r in results if r.status == -1)
    unans = sum(1 for r in results if r.status == 0)
    proc_res = [r for r in results if r.source == "procedural"]
    ha_res = [r for r in results if r.source == "hand_authored"]
    search_ops = sum(r.search_ops for r in results)
    search_cpu_s = sum(r.search_cpu_s for r in results)

    return {
        "seed": seed,
        "domain": dom.name,
        "arm": arm,
        "n_tasks": n,
        "solved": solved,
        "wrong": wrong,
        "unanswered": unans,
        "solve_rate": solved / n if n else 0.0,
        "wrong_rate": wrong / n if n else 0.0,
        "proc_solved": sum(1 for r in proc_res if r.status == 1),
        "proc_total": len(proc_res),
        "ha_solved": sum(1 for r in ha_res if r.status == 1),
        "ha_total": len(ha_res),
        "search_ops": search_ops,
        "discovery_ops": disc_ops,
        "total_ops": search_ops + disc_ops,
        "search_cpu_s": round(search_cpu_s, 6),
        "discovery_cpu_s": round(disc_cpu_s, 6),
        "total_cpu_s": round(search_cpu_s + disc_cpu_s, 6),
        "op_budget_per_task": op_budget,
    }


def run_source_domain(seed: int, raw_fh) -> tuple[list[dict[str, Any]], MetaEvaluator, dict[str, Any]]:
    dom = STR_EDIT_DOMAIN
    learn, test_proc = dom.generate_procedural(seed=seed, n_per_fam=2)
    test_ha = dom.hand_authored_tasks()
    test = test_proc + test_ha
    n_test = len(test)
    summaries: list[dict[str, Any]] = []

    # G0_PLAIN & G0_OE_ONLY
    summaries.append(_eval_arm(dom, "G0_PLAIN", seed, test, OP_BUDGET, None, None, None, False, False, 0, 0.0, raw_fh))
    summaries.append(_eval_arm(dom, "G0_OE_ONLY", seed, test, OP_BUDGET, None, None, None, True, False, 0, 0.0, raw_fh))

    # G1_ALG_PRUNE
    alg = discover_algebraic_laws(dom)
    summaries.append(_eval_arm(dom, "G1_ALG_PRUNE", seed, test, OP_BUDGET, alg, None, None, True, False, alg.discovery_ops, alg.discovery_cpu_s, raw_fh))

    # G2_FLAT_LIB
    lib_flat = mine_flat_library(dom, learn, OP_BUDGET, alg, max_k=8)
    g2_dops = alg.discovery_ops + lib_flat.discovery_ops
    g2_dcpu = alg.discovery_cpu_s + lib_flat.discovery_cpu_s
    summaries.append(_eval_arm(dom, "G2_FLAT_LIB", seed, test, OP_BUDGET, alg, lib_flat, None, True, False, g2_dops, g2_dcpu, raw_fh))

    # G3_IMPROVED_DISC
    lib_g3, r1_res = mine_improved_library(dom, learn, OP_BUDGET, alg, evaluator=None, prefix="m_g3", max_unary=3, max_binary=2, use_inverses=True)
    g3_dops = alg.discovery_ops + lib_g3.discovery_ops
    g3_dcpu = alg.discovery_cpu_s + lib_g3.discovery_cpu_s
    s_g3 = _eval_arm(dom, "G3_IMPROVED_DISC", seed, test, OP_BUDGET, alg, lib_g3, None, True, True, g3_dops, g3_dcpu, raw_fh)
    summaries.append(s_g3)

    # G0_EQ_LEDGER_G3 (equal full-ledger ops per task to G3!)
    eq_b_g3 = max(OP_BUDGET, int(round(s_g3["total_ops"] / max(1, n_test))))
    summaries.append(_eval_arm(dom, "G0_EQ_LEDGER_G3", seed, test, eq_b_g3, None, None, None, False, False, 0, 0.0, raw_fh))

    # G4_META_EVAL
    ev_g4 = evolve_meta_evaluator(dom, learn, OP_BUDGET, alg, lib_g3, pool_limit=POOL_LIMIT, seed=seed)
    g4_dops = g3_dops + ev_g4.calibration_ops
    g4_dcpu = g3_dcpu + ev_g4.calibration_cpu_s
    summaries.append(_eval_arm(dom, "G4_META_EVAL", seed, test, OP_BUDGET, alg, lib_g3, ev_g4, True, True, g4_dops, g4_dcpu, raw_fh))

    # G5_COMPOUND
    lib_g5, _ = mine_improved_library(
        dom, learn, OP_BUDGET, alg, evaluator=ev_g4, base_lib=lib_g3,
        prev_results=r1_res, prefix="r2_g5", max_unary=2, max_binary=1, use_inverses=True,
    )
    g5_dops = alg.discovery_ops + lib_g5.discovery_ops + ev_g4.calibration_ops
    g5_dcpu = alg.discovery_cpu_s + lib_g5.discovery_cpu_s + ev_g4.calibration_cpu_s
    s_g5 = _eval_arm(dom, "G5_COMPOUND", seed, test, OP_BUDGET, alg, lib_g5, ev_g4, True, True, g5_dops, g5_dcpu, raw_fh)
    summaries.append(s_g5)

    # G0_EQ_LEDGER_G5 (equal full-ledger ops per task to G5!)
    eq_b_g5 = max(OP_BUDGET, int(round(s_g5["total_ops"] / max(1, n_test))))
    summaries.append(_eval_arm(dom, "G0_EQ_LEDGER_G5", seed, test, eq_b_g5, None, None, None, False, False, 0, 0.0, raw_fh))

    # G5_NO_ALG_PRUNE causal ablation
    summaries.append(_eval_arm(dom, "G5_NO_ALG_PRUNE", seed, test, OP_BUDGET, None, lib_g5, ev_g4, True, False, lib_g5.discovery_ops + ev_g4.calibration_ops, lib_g5.discovery_cpu_s + ev_g4.calibration_cpu_s, raw_fh))

    # HAND_BASELINE (strongest frozen human-engineered baseline)
    h_alg = hand_algebraic_knowledge(dom)
    h_lib = hand_macro_library(dom)
    h_ev = MetaEvaluator(mode="hand_mdl", pool_limit=POOL_LIMIT, adaptive_pool=True)
    summaries.append(_eval_arm(dom, "HAND_BASELINE", seed, test, OP_BUDGET, h_alg, h_lib, h_ev, True, True, 0, 0.0, raw_fh))

    # RANDOM_CTRL (placebo control)
    r_alg = random_algebraic_knowledge(dom, alg, seed=seed)
    r_lib = random_macro_library(dom, lib_g5, seed=seed)
    r_ev = random_meta_evaluator(seed=seed, pool_limit=POOL_LIMIT)
    summaries.append(_eval_arm(dom, "RANDOM_CTRL", seed, test, OP_BUDGET, r_alg, r_lib, r_ev, True, False, 0, 0.0, raw_fh))

    prov = {
        "seed": seed,
        "domain": dom.name,
        "alg_pruned_unary": len(alg.pruned_unary_pairs),
        "alg_inverses": alg.exact_inverses,
        "alg_comm": sorted(alg.commutative_ops),
        "g3_macros_u": len(lib_g3.unary_macros),
        "g3_macros_b": len(lib_g3.binary_macros),
        "g5_macros_u": len(lib_g5.unary_macros),
        "g5_macros_b": len(lib_g5.binary_macros),
        "g5_markov_keys": len(lib_g5.unary_transitions or {}),
        "g4_evaluator": ev_g4.provenance,
    }
    return summaries, ev_g4, prov


def run_transfer_domain(
    dom: DomainSpec,
    seed: int,
    frozen_ev_from_str: MetaEvaluator,
    raw_fh,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """G6 Zero-Shot Transfer onto unfamiliar domain using frozen G5 meta-system & frozen w*."""
    learn, test_proc = dom.generate_procedural(seed=seed, n_per_fam=2)
    test_ha = dom.hand_authored_tasks()
    test = test_proc + test_ha
    n_test = len(test)
    summaries: list[dict[str, Any]] = []

    # G0_PLAIN & G0_OE_ONLY
    summaries.append(_eval_arm(dom, "G0_PLAIN", seed, test, OP_BUDGET, None, None, None, False, False, 0, 0.0, raw_fh))
    summaries.append(_eval_arm(dom, "G0_OE_ONLY", seed, test, OP_BUDGET, None, None, None, True, False, 0, 0.0, raw_fh))

    # G1_ALG_PRUNE (zero-shot domain-agnostic algebraic probe!)
    alg = discover_algebraic_laws(dom)
    summaries.append(_eval_arm(dom, "G1_ALG_PRUNE", seed, test, OP_BUDGET, alg, None, None, True, False, alg.discovery_ops, alg.discovery_cpu_s, raw_fh))

    # G6 Zero-Shot: run frozen G5 discoverer (R1 + incremental R2) with FROZEN w* from StrEditDSL (ZERO retuning!)
    frozen_ev = MetaEvaluator(
        mode="evolved",
        weights=list(frozen_ev_from_str.weights),
        pool_limit=POOL_LIMIT,
        adaptive_pool=True,
        provenance={"transferred_zero_shot_from": "StrEditDSL", "weights": list(frozen_ev_from_str.weights)},
    )
    lib_r1, r1_res = mine_improved_library(dom, learn, OP_BUDGET, alg, evaluator=None, prefix="m_g6r1", max_unary=3, max_binary=2, use_inverses=True)
    lib_g6, _ = mine_improved_library(
        dom, learn, OP_BUDGET, alg, evaluator=frozen_ev, base_lib=lib_r1,
        prev_results=r1_res, prefix="r2_g6", max_unary=2, max_binary=1, use_inverses=True,
    )
    g6_dops = alg.discovery_ops + lib_g6.discovery_ops
    g6_dcpu = alg.discovery_cpu_s + lib_g6.discovery_cpu_s

    # G6_NO_META_EVAL (ablation: same discovered alg + lib, naive first-fit evaluator!)
    summaries.append(_eval_arm(dom, "G6_NO_META_EVAL", seed, test, OP_BUDGET, alg, lib_g6, None, True, True, g6_dops, g6_dcpu, raw_fh))

    # G6_ZERO_SHOT (full frozen transfer including frozen Meta-Evaluator w*!)
    s_g6 = _eval_arm(dom, "G6_ZERO_SHOT", seed, test, OP_BUDGET, alg, lib_g6, frozen_ev, True, True, g6_dops, g6_dcpu, raw_fh)
    summaries.append(s_g6)

    # G0_EQ_LEDGER_G6 (G0_PLAIN given 100% of G6's full-ledger total ops per task!)
    eq_b_g6 = max(OP_BUDGET, int(round(s_g6["total_ops"] / max(1, n_test))))
    summaries.append(_eval_arm(dom, "G0_EQ_LEDGER_G6", seed, test, eq_b_g6, None, None, None, False, False, 0, 0.0, raw_fh))

    # HAND_BASELINE
    h_alg = hand_algebraic_knowledge(dom)
    h_lib = hand_macro_library(dom)
    h_ev = MetaEvaluator(mode="hand_mdl", pool_limit=POOL_LIMIT, adaptive_pool=True)
    summaries.append(_eval_arm(dom, "HAND_BASELINE", seed, test, OP_BUDGET, h_alg, h_lib, h_ev, True, True, 0, 0.0, raw_fh))

    # RANDOM_CTRL
    r_alg = random_algebraic_knowledge(dom, alg, seed=seed)
    r_lib = random_macro_library(dom, lib_g6, seed=seed)
    r_ev = random_meta_evaluator(seed=seed, pool_limit=POOL_LIMIT)
    summaries.append(_eval_arm(dom, "RANDOM_CTRL", seed, test, OP_BUDGET, r_alg, r_lib, r_ev, True, False, 0, 0.0, raw_fh))

    prov = {
        "seed": seed,
        "domain": dom.name,
        "alg_pruned_unary": len(alg.pruned_unary_pairs),
        "alg_inverses": alg.exact_inverses,
        "alg_comm": sorted(alg.commutative_ops),
        "alg_idemp_bin": sorted(alg.idempotent_binary_ops),
        "alg_annih_bin": sorted(alg.annihilating_binary_ops),
        "g6_macros_u": [str(v) for v in lib_g6.unary_macros.values()],
        "g6_macros_b": [str(v) for v in lib_g6.binary_macros.values()],
        "g6_markov_keys": len(lib_g6.unary_transitions or {}),
        "transferred_weights": list(frozen_ev_from_str.weights),
    }
    return summaries, prov


def main() -> None:
    guard = MCPGateV13Guard(ROOT)
    receipt = guard.authorize_action(
        action="confirmatory_run",
        actor="CAIN42-V13-Confirmatory",
        scope="20_seeds_3_domains_G0_to_G6",
        auth_token="CAIN42-V13-AUTH:confirmatory_run:frozen-20261216-v13",
        requested_workers=1,
    )
    print(f"MCPGate authorized confirmatory_run: receipt={receipt['receipt_sha256'][:16]}...")

    raw_dir = ROOT / "raw"
    raw_dir.mkdir(parents=True, exist_ok=True)
    raw_tasks_path = raw_dir / "v13_raw_evaluations.jsonl"
    summary_path = raw_dir / "v13_seed_summaries.jsonl"
    prov_path = raw_dir / "v13_discovery_provenance.jsonl"
    env_path = raw_dir / "v13_environment.json"

    t_wall0 = time.monotonic()
    t_cpu0 = time.process_time()

    total_evals = 0
    with raw_tasks_path.open("w", encoding="utf-8") as raw_fh, \
         summary_path.open("w", encoding="utf-8") as sum_fh, \
         prov_path.open("w", encoding="utf-8") as prov_fh:

        for idx, seed in enumerate(SEEDS, 1):
            guard.check_resources(requested_workers=1)
            st0 = time.monotonic()

            str_sums, frozen_ev, str_prov = run_source_domain(seed, raw_fh)
            grid_sums, grid_prov = run_transfer_domain(GRID_2D_DOMAIN, seed, frozen_ev, raw_fh)
            logic_sums, logic_prov = run_transfer_domain(LOGIC_CIRC_DOMAIN, seed, frozen_ev, raw_fh)

            seed_sums = str_sums + grid_sums + logic_sums
            for s in seed_sums:
                sum_fh.write(json.dumps(s, sort_keys=True) + "\n")
                total_evals += s["n_tasks"]
            for p in (str_prov, grid_prov, logic_prov):
                prov_fh.write(json.dumps(p, sort_keys=True) + "\n")

            raw_fh.flush()
            sum_fh.flush()
            prov_fh.flush()

            guard.write_checkpoint(f"seed_{seed}", {
                "seed": seed,
                "n_summaries": len(seed_sums),
                "str_g5_rate": next(x["solve_rate"] for x in str_sums if x["arm"] == "G5_COMPOUND"),
                "grid_g6_rate": next(x["solve_rate"] for x in grid_sums if x["arm"] == "G6_ZERO_SHOT"),
                "logic_g6_rate": next(x["solve_rate"] for x in logic_sums if x["arm"] == "G6_ZERO_SHOT"),
            })
            gc.collect()
            dt = time.monotonic() - st0
            s_str = next(x["solve_rate"] for x in str_sums if x["arm"] == "G5_COMPOUND")
            s_grd = next(x["solve_rate"] for x in grid_sums if x["arm"] == "G6_ZERO_SHOT")
            s_lgc = next(x["solve_rate"] for x in logic_sums if x["arm"] == "G6_ZERO_SHOT")
            print(
                f"[{idx:2d}/{len(SEEDS)}] seed={seed} done in {dt:4.1f}s | "
                f"Str G5={100*s_str:5.1f}% | Grid G6={100*s_grd:5.1f}% | Logic G6={100*s_lgc:5.1f}%",
                flush=True,
            )

    wall_s = time.monotonic() - t_wall0
    cpu_s = time.process_time() - t_cpu0
    snap = guard.resource_snapshot()
    env_meta = {
        "timestamp_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "python_version": sys.version,
        "platform": platform.platform(),
        "machine": platform.machine(),
        "seeds": SEEDS,
        "op_budget": OP_BUDGET,
        "pool_limit": POOL_LIMIT,
        "total_evaluations": total_evals,
        "wall_seconds": round(wall_s, 3),
        "cpu_seconds": round(cpu_s, 3),
        "resource_snapshot": snap,
        "authorization_receipt": receipt["receipt_sha256"],
    }
    env_path.write_text(json.dumps(env_meta, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(f"\nCONFIRMATORY COMPLETE: {total_evals} evals in {wall_s:.1f}s wall ({cpu_s:.1f}s CPU), peak_rss={snap['peak_rss_mb']}MB")


if __name__ == "__main__":
    main()
