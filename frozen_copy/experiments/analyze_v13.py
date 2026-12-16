#!/usr/bin/env python3
"""CAIN-42 Superorganism V13 — Exact Statistical Audit & Hypothesis Evaluation.

Recomputes every aggregate metric, full-ledger ops/CPU ratio, exact binomial sign
test (`math.comb`), deterministic paired bootstrap 95% CI, and Holm-Bonferroni
adjusted p-value across the 10 preregistered primary hypotheses directly from
raw JSONL records.
"""
from __future__ import annotations

import collections
import json
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "engine"))
sys.path.insert(0, str(ROOT / "governor"))

from exact_stats import holm_bonferroni, summarize_paired_contrast
from mcpgate_guard import MCPGateV13Guard


def load_jsonl(path: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def main() -> None:
    guard = MCPGateV13Guard(ROOT)
    guard.authorize_action(
        action="statistical_audit",
        actor="CAIN42-V13-Auditor",
        scope="exact_stats_10_preregistered_hypotheses",
        auth_token="CAIN42-V13-AUTH:statistical_audit:audit-v13-001",
    )

    sums = load_jsonl(ROOT / "raw" / "v13_seed_summaries.jsonl")
    raw_rows = load_jsonl(ROOT / "raw" / "v13_raw_evaluations.jsonl")

    # Group summaries by (domain, arm) -> list sorted by seed
    by_dom_arm: dict[tuple[str, str], list[dict[str, Any]]] = collections.defaultdict(list)
    for row in sums:
        by_dom_arm[(row["domain"], row["arm"])].append(row)
    for k in by_dom_arm:
        by_dom_arm[k].sort(key=lambda r: r["seed"])

    # Index raw task statuses by (domain, arm, seed, task_id) for exact McNemar task-level wins/losses
    task_status: dict[tuple[str, str, int, str], int] = {}
    for r in raw_rows:
        task_status[(r["domain"], r["arm"], r["seed"], r["task_id"])] = r["status"]

    def arm_table(dom: str) -> dict[str, dict[str, Any]]:
        out: dict[str, dict[str, Any]] = {}
        arms = sorted({a for (d, a) in by_dom_arm if d == dom})
        for arm in arms:
            rows = by_dom_arm[(dom, arm)]
            n_tot = sum(r["n_tasks"] for r in rows)
            s_tot = sum(r["solved"] for r in rows)
            w_tot = sum(r["wrong"] for r in rows)
            p_s = sum(r["proc_solved"] for r in rows)
            p_n = sum(r["proc_total"] for r in rows)
            h_s = sum(r["ha_solved"] for r in rows)
            h_n = sum(r["ha_total"] for r in rows)
            tot_ops = sum(r["total_ops"] for r in rows)
            s_ops = sum(r["search_ops"] for r in rows)
            d_ops = sum(r["discovery_ops"] for r in rows)
            tot_cpu = sum(r["total_cpu_s"] for r in rows)
            s_cpu = sum(r["search_cpu_s"] for r in rows)
            d_cpu = sum(r["discovery_cpu_s"] for r in rows)
            out[arm] = {
                "n_seeds": len(rows),
                "n_evals": n_tot,
                "solved": s_tot,
                "wrong": w_tot,
                "solve_rate": s_tot / n_tot if n_tot else 0.0,
                "wrong_rate": w_tot / n_tot if n_tot else 0.0,
                "proc_solve_rate": p_s / p_n if p_n else 0.0,
                "ha_solve_rate": h_s / h_n if h_n else 0.0,
                "search_ops": s_ops,
                "discovery_ops": d_ops,
                "total_ops": tot_ops,
                "search_cpu_s": round(s_cpu, 4),
                "discovery_cpu_s": round(d_cpu, 4),
                "total_cpu_s": round(tot_cpu, 4),
            }
        return out

    def paired_contrast(dom: str, arm_a: str, arm_b: str, name: str, metric: str = "solve_rate") -> dict[str, Any]:
        ra = by_dom_arm[(dom, arm_a)]
        rb = by_dom_arm[(dom, arm_b)]
        assert [r["seed"] for r in ra] == [r["seed"] for r in rb]
        va = [r[metric] for r in ra]
        vb = [r[metric] for r in rb]
        # Task-level exact paired gains/losses
        tw, tl = 0, 0
        if metric == "solve_rate":
            keys_a = [(r["seed"], r["task_id"]) for r in raw_rows if r["domain"] == dom and r["arm"] == arm_a]
            for sd, tid in keys_a:
                sa = 1 if task_status[(dom, arm_a, sd, tid)] == 1 else 0
                sb = 1 if task_status[(dom, arm_b, sd, tid)] == 1 else 0
                if sa > sb:
                    tw += 1
                elif sb > sa:
                    tl += 1
        res = summarize_paired_contrast(name, va, vb, task_wins=tw if metric == "solve_rate" else None, task_losses=tl if metric == "solve_rate" else None)
        ops_a = sum(r["total_ops"] for r in ra)
        ops_b = sum(r["total_ops"] for r in rb)
        cpu_a = sum(r["total_cpu_s"] for r in ra)
        cpu_b = sum(r["total_cpu_s"] for r in rb)
        res["domain"] = dom
        res["arm_a"] = arm_a
        res["arm_b"] = arm_b
        res["full_ledger_ops_ratio_a_over_b"] = round(ops_a / max(1, ops_b), 4)
        res["full_ledger_cpu_ratio_a_over_b"] = round(cpu_a / max(1e-9, cpu_b), 4)
        return res

    # 10 Preregistered Primary Hypotheses
    primary_specs = [
        ("H1_STR_G3_VS_G0_EQ", "StrEditDSL", "G3_IMPROVED_DISC", "G0_EQ_LEDGER_G3", 0.05, 1.05),
        ("H2_STR_G5_VS_G0_EQ", "StrEditDSL", "G5_COMPOUND", "G0_EQ_LEDGER_G5", 0.05, None),
        ("H3_STR_G3_VS_G2_FLAT", "StrEditDSL", "G3_IMPROVED_DISC", "G2_FLAT_LIB", 0.0, None),
        ("H4_STR_G5_VS_RANDOM", "StrEditDSL", "G5_COMPOUND", "RANDOM_CTRL", 0.10, None),
        ("H5_STR_G5_VS_HAND", "StrEditDSL", "G5_COMPOUND", "HAND_BASELINE", 0.02, None),
        ("H6_STR_G5_VS_G4_COMPOUND", "StrEditDSL", "G5_COMPOUND", "G4_META_EVAL", 0.0, None),
        ("H7_GRID_G6_VS_G0_EQ", "Grid2DDSL", "G6_ZERO_SHOT", "G0_EQ_LEDGER_G6", 0.05, None),
        ("H8_GRID_G6_VS_RANDOM", "Grid2DDSL", "G6_ZERO_SHOT", "RANDOM_CTRL", 0.10, None),
        ("H9_LOGIC_G6_VS_G0_EQ", "LogicCircDSL", "G6_ZERO_SHOT", "G0_EQ_LEDGER_G6", 0.05, None),
        ("H10_LOGIC_META_EVAL_VS_NAIVE", "LogicCircDSL", "G6_ZERO_SHOT", "G6_NO_META_EVAL", 0.0, None),
    ]

    primaries: list[dict[str, Any]] = []
    for h_id, dom, a, b, min_bar, max_cpu_ratio in primary_specs:
        c = paired_contrast(dom, a, b, h_id, "solve_rate")
        c["min_bar"] = min_bar
        c["max_cpu_ratio"] = max_cpu_ratio
        if h_id == "H10_LOGIC_META_EVAL_VS_NAIVE":
            w_c = paired_contrast(dom, a, b, h_id + "_WRONG_RATE", "wrong_rate")
            c["wrong_rate_diff"] = w_c["diff"]
            c["wrong_rate_ci_95"] = w_c["ci_95"]
            c["wrong_rate_p_seed_two_sided"] = w_c["p_seed_two_sided"]
        primaries.append(c)

    holm_ps = holm_bonferroni([p["p_seed_two_sided"] for p in primaries])
    for p, hp in zip(primaries, holm_ps):
        p["p_holm"] = hp
        meets_bar = (p["diff"] > 0.0) if p["min_bar"] == 0.0 else (p["diff"] >= p["min_bar"])
        meets_cpu = True if p["max_cpu_ratio"] is None else (p["full_ledger_cpu_ratio_a_over_b"] <= p["max_cpu_ratio"])
        meets_wrong = True if "wrong_rate_diff" not in p else (p["wrong_rate_diff"] < 0.0)
        if meets_bar and meets_cpu and meets_wrong and hp < 0.05:
            p["verdict"] = "SUPPORTED"
        elif p["diff"] < 0.0 and hp < 0.05:
            p["verdict"] = "REGRESSION"
        else:
            p["verdict"] = "NOT_SUPPORTED"

    # Secondary / ablation / diagnostic contrasts (clearly separated from preregistered primary family)
    secondaries = [
        paired_contrast("StrEditDSL", "G1_ALG_PRUNE", "G0_PLAIN", "SEC_STR_G1_VS_G0_PLAIN"),
        paired_contrast("StrEditDSL", "G5_COMPOUND", "G5_NO_ALG_PRUNE", "SEC_STR_G5_VS_NO_ALG_ABLATION"),
        paired_contrast("StrEditDSL", "G3_IMPROVED_DISC", "HAND_BASELINE", "SEC_STR_G3_VS_HAND"),
        paired_contrast("StrEditDSL", "G4_META_EVAL", "G3_IMPROVED_DISC", "SEC_STR_G4_VS_G3"),
        paired_contrast("Grid2DDSL", "G6_ZERO_SHOT", "HAND_BASELINE", "SEC_GRID_G6_VS_HAND"),
        paired_contrast("Grid2DDSL", "G6_ZERO_SHOT", "G6_NO_META_EVAL", "SEC_GRID_G6_META_EVAL"),
        paired_contrast("Grid2DDSL", "G1_ALG_PRUNE", "G0_PLAIN", "SEC_GRID_G1_VS_G0_PLAIN"),
        paired_contrast("LogicCircDSL", "G6_ZERO_SHOT", "HAND_BASELINE", "SEC_LOGIC_G6_VS_HAND"),
        paired_contrast("LogicCircDSL", "G1_ALG_PRUNE", "G0_PLAIN", "SEC_LOGIC_G1_VS_G0_PLAIN"),
    ]

    report = {
        "scientific_status": {
            "AGI": "NOT ESTABLISHED",
            "RSI": "EXPERIMENTAL",
            "LEVEL_E": "NOT ESTABLISHED",
            "independent_external_replications": 0,
        },
        "domain_tables": {
            "StrEditDSL": arm_table("StrEditDSL"),
            "Grid2DDSL": arm_table("Grid2DDSL"),
            "LogicCircDSL": arm_table("LogicCircDSL"),
        },
        "primary_hypotheses": primaries,
        "primary_supported_count": sum(1 for p in primaries if p["verdict"] == "SUPPORTED"),
        "primary_total_count": len(primaries),
        "secondary_diagnostics": secondaries,
    }

    out_path = ROOT / "experiments" / "V13_STATISTICAL_AUDIT.json"
    out_path.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")

    # Pretty console summary
    print("=== V13 STATISTICAL AUDIT SUMMARY ===")
    for dom in ("StrEditDSL", "Grid2DDSL", "LogicCircDSL"):
        print(f"\n--- {dom} ---")
        for arm, st in report["domain_tables"][dom].items():
            print(
                f"  {arm:20s} solved={100*st['solve_rate']:5.1f}% (proc={100*st['proc_solve_rate']:5.1f}% ha={100*st['ha_solve_rate']:5.1f}%) "
                f"wrong={100*st['wrong_rate']:4.1f}% | tot_ops={st['total_ops']:9d} tot_cpu={st['total_cpu_s']:6.2f}s"
            )
    print(f"\n--- 10 PREREGISTERED PRIMARY HYPOTHESES ({report['primary_supported_count']}/{report['primary_total_count']} SUPPORTED) ---")
    for p in primaries:
        extra = f" wrong_diff={100*p['wrong_rate_diff']:+.2f}pp" if "wrong_rate_diff" in p else ""
        print(
            f"  {p['contrast']:30s} diff={100*p['diff']:+6.2f}pp CI=[{100*p['ci_95'][0]:+5.2f},{100*p['ci_95'][1]:+5.2f}] "
            f"seeds={p['seed_wins']}+/{p['seed_losses']}-/{p['seed_ties']}= p_holm={p['p_holm']:.5f} "
            f"ops_r={p['full_ledger_ops_ratio_a_over_b']:.3f} cpu_r={p['full_ledger_cpu_ratio_a_over_b']:.3f}{extra} -> {p['verdict']}"
        )


if __name__ == "__main__":
    main()
