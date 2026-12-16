# CAIN-42 Superorganism V13 — Preregistered Confirmatory Protocol

**Mandatory Scientific Status:**
`AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED · Independent external replications: 0`

**Study ID:** `CAIN42-SUPERORGANISM-V13-MERT` (Meta-Evaluation & Representation Transfer, G0→G6)  
**Pre-Run Freeze Scope:** This document, `engine/domains.py`, `engine/v13_rsi_engine.py`, `engine/exact_stats.py`, `governor/mcpgate_guard.py`, `experiments/run_v13_confirmatory.py`, and `experiments/analyze_v13.py` are hashed into `FROZEN.sha256` with UTC timestamp **prior to** executing confirmatory seeds `101..120` or running ANY experiment on the unfamiliar transfer domains (`Grid2DDSL`, `LogicCircDSL`).

## 1. Scientific Motivation & Bottlenecks Targeted
Building on verified CAIN-42 historical evidence (V6–V11, DISCOP-1/2, ASCENT-1):
- **V10 equal-time wall:** Per-node heuristic clue scoring cost more CPU time than it saved. V13 uses **O(1) algebraic pair pruning** and **zero-overhead learned operator priority ordering**.
- **DISCOP-1 library bloat:** Unpruned macro addition inflated branching factor. V13 compares naive flat libraries (`G2_FLAT_LIB`) against **anti-unification + exact bidirectional inverses + strict CPU/ops Pareto gating** (`G3_IMPROVED_DISC`, `G5_COMPOUND`).
- **V11 fixed-evaluator overfitting:** Static first-fit selection produced hidden-test false positives. V13 autonomously evolves an 8-feature domain-agnostic **Meta-Evaluator** (`G4_META_EVAL`) strictly on internal development pools (zero hidden-test access) and transfers its frozen weights `w*` zero-shot into unfamiliar domains (`G6_ZERO_SHOT`).
- **Cross-domain transfer:** Previous studies focused on integer lists, bitvectors, or single-domain synthetic arrays. V13 evaluates **three structurally distinct domains** sharing zero data types or primitives:
  1. `StrEditDSL` (Source: 1D Unicode string & token transformations; 24 disjoint procedural families + 30 hand-authored tasks; 3 visible / 7 hidden examples).
  2. `Grid2DDSL` (Unfamiliar Transfer A: 2D spatial/topological color grids; 20 disjoint procedural families + 24 hand-authored ARC-style tasks; 3 visible / 7 hidden examples).
  3. `LogicCircDSL` (Unfamiliar Transfer B: 4-variable Boolean combinational circuits with partial truth-table supervision; 20 disjoint procedural families + 24 hand-authored circuits; 8 visible / 8 hidden rows).

## 2. Frozen Design Parameters
- **Confirmatory Seeds:** `101, 102, ..., 120` (20 fresh seeds; dev calibration used `StrEditDSL` seed `0` only; `Grid2DDSL` and `LogicCircDSL` were untouched prior to freeze).
- **Per-Task Search Op Budget:** `3,000` primitive ops (`max_cost = 5`, `pool_limit = 8`).
- **Total Confirmatory Evaluations:** `27,040` test evaluations (`12,960` on `StrEditDSL` across 12 arms + `7,040` on `Grid2DDSL` across 8 arms + `7,040` on `LogicCircDSL` across 8 arms).
- **Full-Ledger Accounting:** Every op and monotonic process CPU second (`time.process_time()`) of algebraic probing, Round-1/Round-2 mining, Pareto gating, Meta-Evaluator calibration, candidate feature extraction, and test search is recorded in raw JSONL and amortized in equal-ledger controls (`G0_EQ_LEDGER_*`).
- **Statistical Engine:** Exact integer combinatorics (`math.comb`) two-sided paired binomial sign test across seeds, deterministic paired bootstrap 95% CI (4,000 resamples, seed `20261216`), and Holm-Bonferroni correction across the 10 preregistered primary hypotheses (`alpha = 0.05`).

## 3. Preregistered Primary Hypotheses (10-Test Holm Family)
A hypothesis is marked **SUPPORTED** only if its effect meets the stated minimum bar AND its Holm-Bonferroni adjusted two-sided exact seed sign-test p-value satisfies `p_holm < 0.05` (and any stated compute condition holds). Otherwise it is marked **NOT SUPPORTED** (or **REGRESSION** if significantly negative).

1. **`H1_STR_G3_VS_G0_EQ`**: On `StrEditDSL`, `G3_IMPROVED_DISC` beats `G0_EQ_LEDGER_G3` by `>= +0.05` solve rate (`p_holm < 0.05`) at full-ledger CPU ratio `<= 1.05`.
2. **`H2_STR_G5_VS_G0_EQ`**: On `StrEditDSL`, `G5_COMPOUND` beats `G0_EQ_LEDGER_G5` by `>= +0.05` solve rate (`p_holm < 0.05`).
3. **`H3_STR_G3_VS_G2_FLAT`**: On `StrEditDSL`, `G3_IMPROVED_DISC` beats naive `G2_FLAT_LIB` (`diff > 0`, `p_holm < 0.05`).
4. **`H4_STR_G5_VS_RANDOM`**: On `StrEditDSL`, `G5_COMPOUND` beats `RANDOM_CTRL` by `>= +0.10` (`p_holm < 0.05`).
5. **`H5_STR_G5_VS_HAND`**: On `StrEditDSL`, `G5_COMPOUND` beats frozen `HAND_BASELINE` by `>= +0.02` (`p_holm < 0.05`).
6. **`H6_STR_G5_VS_G4_COMPOUND`**: On `StrEditDSL`, `G5_COMPOUND` strictly beats `G4_META_EVAL` (`diff > 0`, `p_holm < 0.05`) — direct test of Round-2 recursive compounding.
7. **`H7_GRID_G6_VS_G0_EQ`**: Zero-shot transfer on `Grid2DDSL`: `G6_ZERO_SHOT` beats `G0_EQ_LEDGER_G6` by `>= +0.05` (`p_holm < 0.05`).
8. **`H8_GRID_G6_VS_RANDOM`**: Zero-shot transfer on `Grid2DDSL`: `G6_ZERO_SHOT` beats `RANDOM_CTRL` by `>= +0.10` (`p_holm < 0.05`).
9. **`H9_LOGIC_G6_VS_G0_EQ`**: Zero-shot transfer on `LogicCircDSL`: `G6_ZERO_SHOT` beats `G0_EQ_LEDGER_G6` by `>= +0.05` (`p_holm < 0.05`).
10. **`H10_LOGIC_META_EVAL_VS_NAIVE`**: Zero-shot Meta-Evaluator transfer on `LogicCircDSL`: `G6_ZERO_SHOT` (using frozen `w*` learned strictly on `StrEditDSL`) beats `G6_NO_META_EVAL` (first-fit) in hidden solve rate (`diff > 0`, `p_holm < 0.05`) AND reduces visible-pass/hidden-fail overfitting rate (`delta_wrong < 0`).

## 4. Governance & Scope Boundaries
- Executed strictly under `MCPGateV13Guard` default-deny authorization with hash-chained receipts.
- Zero access to protected DISCOP Phase-III datasets, LIB-2, or active `superorganism-v12-*` directories.
- Zero external communications or paid API calls.
- All results are internal development/confirmatory evidence (`Independent external replications: 0`).
