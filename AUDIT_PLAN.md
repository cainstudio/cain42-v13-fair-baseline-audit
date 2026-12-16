# Audit plan: CAIN-42 V13 (written before V13 finished and before any audit arm was run)

AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED · external replications: 0

Internal check by a different AI session (Claude) from the agent that built V13. It is not an external replication.

Seen before writing this: V13 code and preregistration, and raw rows for seed 101 in part (dedup-only solved 36/54, plain 17/54, G1 36/54).

## Concern
V13's equal-compute baseline (`G0_EQ_LEDGER_*`) switches off observational-equivalence deduplication, a textbook
technique that every improved V13 arm uses. H1, H2, H7 and H9 could therefore pass because of deduplication, not discovery.

## Added controls (same engine code, unchanged)
- `OE_EQ`: deduplication on, nothing learned, per-task budget = the learned arm's total ledger / test tasks (V13's own rule).
- `HAND_EQ`: V13's handwritten baseline with that same budget.

## Seeds
A: V13's seeds 101-120 (also re-checks that the V13 arms reproduce). B: fresh seeds 301-320, used for the verdicts.

## Planned tests on seeds B (Holm over 4, alpha 0.05)
T1 String G3 - OE_EQ; T2 String G5 - OE_EQ; T3 Grid G6 - OE_EQ; T4 Logic G6 - OE_EQ.
Bar: V13's own, +0.05. "Survives" = mean >= 0.05, Holm p < 0.05 AND 95% family-cluster bootstrap interval above 0.
"Reversed" = the whole interval is below 0. Anything else = "not shown".
p: exact sign test over task families (mean difference per family over seeds), because the handwritten tasks repeat
in every seed, so seeds are not independent. The seed-level sign test is also reported.
Prediction: T1-T3 do not survive. T4 unsure.

## Descriptive checks
- Rescore every V13 row with separately written primitives.
- Share of seeds whose "evolved" evaluator weights are all zero (then it is identical to first-fit).
- Share of test tasks whose reference program also appears among that seed's learning tasks, and scores without them.

Added after a smoke run on development seed 0, before the freeze: on that one seed the learned arms beat OE_EQ by
+0.056 (T1), +0.019 (T2), +0.159 (T3) and +0.068 (T4). The predictions above were written first and stay unchanged.
