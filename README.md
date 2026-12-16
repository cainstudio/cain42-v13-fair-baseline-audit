# Audit of CAIN-42 V13: was the gain discovery, or a weak baseline?

AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED

This is an internal study. External verification of CAIN-42: [Amanda](https://github.com/cainstudio/cain-42-external-review-ledger) (signed paid offline review, 165 checks across 100 repositories) · [Darla Brown](https://zenodo.org/records/25246277) (signed reproduction of the frozen KSR-81R engine; run output not public yet). Neither covered this study.

**V13's learning makes each search cheaper, but on these test sets it does not earn back what the learning costs.** Against a baseline that also removes duplicate programs and spends the same total operations, V13 shows no reliable advantage in any of its three domains. One planned test, on grids, did pass under V13's own looser budget rule.

[V13](https://github.com/cainstudio/cain42-superorganism-v13-meta-eval-transfer) (commit `1aa2002`) reported 6 of 10 planned tests supported. Its raw data is sound: a separately written interpreter agreed with all 27,004 verdicts. The problem is the baseline. `G0_EQ_LEDGER` runs with duplicate removal switched off, while every improved version has it on. Duplicate removal is a textbook technique, not something V13 discovered.

This is an internal check by a different AI session (Claude) from the agent that built V13. It is not an external replication.

## Planned tests
20 fresh seeds (301-320). The baseline here removes duplicates, learns nothing, and gets the per-task budget V13's own rule gives.

| Test | V13 version | Baseline | Gain, points [95% interval] | Holm p | Result |
|---|---|---|---|---|---|
| T1 strings, G3 | 70.3% | 70.8% | -0.6 [-3.3, +3.0] | 0.45 | Not shown |
| T2 strings, G5 | 70.7% | 70.8% | -0.1 [-2.6, +3.3] | 0.45 | Not shown |
| **T3 grids, G6** | 70.6% | 61.9% | **+8.8 [+3.2, +15.7]** | 0.030 | **Survives** |
| T4 logic, G6 | 4.8% | 2.3% | +2.5 [+0.2, +5.8] | 0.38 | Not shown |

We predicted that T3 would fail too. That prediction was wrong.

**How firm is T3?** The same test on V13's own seeds gives almost the same gain, +8.6 [+3.1, +15.5], but Holm p is 0.23, so it would not pass there. Grids also show no reliable gain over V13's handwritten version at the same budget (+0.5 [-2.4, +3.7]).

## Same total operations (exploratory, added after the freeze)
V13 equalises the budget *limit*, but its baseline stops early on tasks it solves and so spends less. This control matches actual spending: one common limit per seed, set from operation counts and never from scores. The engine's storage and depth caps are raised so the baseline can use the larger limit (`EXTRA.diff`).

| Version | V13 version | Baseline | Gain, points [95% interval] | p, uncorrected | V13 operations / baseline operations |
|---|---|---|---|---|---|
| Strings, G3 | 70.3% | 70.9% | -0.6 [-3.3, +2.7] | 0.227 | 1.000 |
| Strings, G5 | 70.7% | 73.6% | -2.9 [-5.8, -0.6] | 0.039 | 1.000 |
| Grids, G6 | 70.6% | 77.6% | -6.9 [-14.8, +1.0] | 0.383 | 1.000 |
| Logic, G6 | 4.8% | 2.3% | +2.5 [+0.2, +5.8] | 0.125 | 1.000 |

The grid result that passed above reverses sign here, with an interval that includes zero.

**The answer depends on who pays for learning.** Learning takes 38-63% of V13's operations, spread over only 44-54 test tasks per seed. If that cost is left out, V13 leads clearly on strings and grids:

| Version | V13 version | Baseline | Gain without learning cost [95% interval] |
|---|---|---|---|
| Strings, G3 | 70.3% | 51.3% | +19.0 [+11.7, +26.5] |
| Strings, G5 | 70.7% | 55.1% | +15.6 [+9.2, +22.2] |
| Grids, G6 | 70.6% | 59.8% | +10.8 [+4.6, +18.4] |
| Logic, G6 | 4.8% | 2.3% | +2.5 [+0.2, +5.8] |

So the learning might pay off over many more tasks. Nobody has tested that yet. V13's versions also search backwards through inverse operations, which this baseline does not, so this lead may not be all due to learned functions. That was not separated here.

## Other findings
- **V13 does not rerun exactly.** Its gate for accepting a learned function compares measured processor time, so the result depends on how busy the machine is. Eight identical builds for seed 119 gave three different libraries (`results/same_hash_repeat_119.txt`). In our rerun of V13's seeds, 256 of 12,425 rows differed and 17 verdicts changed. Future gates should count operations, not seconds.
- **The "evolved" evaluator was often switched off.** All its weights are zero in 9 of V13's 20 seeds and 4 of our 20, which makes it the same as taking the first answer. This helps explain V13's null result H10.
- **The second learning round added nothing**, as V13 itself reported (H6): G5 - G3 was +0.5 points [-0.2, +1.3] on fresh seeds.
- **Seeds are not independent.** The 78 handwritten tasks are the same in every seed, so V13's sign tests over 20 seeds overstate the evidence. We test over task families instead.
- **Some test tasks repeat a learning task's solution:** 11% on strings, 8% on grids, 7% on logic in V13's seeds. Leaving them out gives similar gains in the planned tests (`results/fresh_analysis.txt`).

## What this means for V13's claims
| V13 claim | After this audit |
|---|---|
| H2: G5 beats equal compute on strings (+19.8) | Not supported once the baseline removes duplicates |
| H7: transfer to grids beats equal compute (+12.5) | Holds under V13's budget rule (+8.8); not supported at equal total operations (-6.9 [-14.8, +1.0]) |
| H3, H4, H5, H8 | Not tested here |
| H1, H6, H9, H10 | V13 already reported these as not supported |

## Limits
- The audit uses V13's engine and task generator. Only the scoring interpreter and statistics were written separately.
- The auditor had seen V13's plan, code and part of seed 101 before planning, and one development seed before the freeze (`AUDIT_PLAN.md`).
- The freeze time is our own record, with no outside timestamp.
- "Families" follow V13's labels. Some differently named families are close relatives.

## Check it
```
python3 -B verify.py      # standard library only
```
To rerun: `python3 -B controls.py 301 320 out.jsonl`. Verdicts can differ slightly, because of the timing gate described above.

`AUDIT_PLAN.md` and the files in `AUDIT_FROZEN.sha256` are as frozen. `frozen_copy/` is V13's code (MIT licence). `controls_extra.py` and `uncapped/` belong to the exploratory control.
