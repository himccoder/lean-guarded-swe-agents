# Lean-guarded SWE agents

Guarding an LLM coding agent with checks derived **only from the task text**, where the decision to refuse a submission is made by a small decision procedure written and **proved correct in Lean 4**.

Research project, Fall 2026. Agent: DeepSeek-V4.1-Flash in mini-swe-agent. Benchmarks: DeepSWE v1.1 and SWE-bench Pro.

## Contents

1. [Research question](#research-question)
2. [Results at a glance](#results-at-a-glance)
3. [How the guard works](#how-the-guard-works)
4. [Experiments and results](#experiments-and-results)
5. [What we learned](#what-we-learned)
6. [Limitations and next steps](#limitations-and-next-steps)
7. [Repository layout](#repository-layout)
8. [Building and running](#building-and-running)

---

## Research question

Can online checks derived only from a task's specification raise an LLM coding agent's success rate, if a formally verified Lean procedure makes the refuse/accept decision? The checks may never see the hidden tests or the reference solution.

Sub-questions:
- Is the measured baseline trustworthy, and where do the agent's failures come from?
- Does a specific refusal ("requirement X is violated: expected …, observed …") repair failing submissions, and at what cost to correct ones?
- Is any benefit due to the refusal's *content*, or just to the extra turn? This is tested with a control arm that refuses with a generic "re-check everything" message.
- Which kinds of checks cause false alarms and harm?

## Results at a glance

- **Specific refusals repair failing patches; generic ones mostly don't.** Over three guarded runs the guard's refusals repaired **7 of 13** failing patches. Over two control runs a generic refusal repaired **1 of 15** (Fisher exact, two-sided, **p = 0.011**).
- **Specific refusals are not free.** The guard broke 2 of 14 correct patches; the generic refusal broke 0 of 29 (p = 0.10). Both harms came from checks that pinned a detail the task text does not state.
- **A generic refusal is often ignored.** After it, the agent left its patch unchanged in 10 of 21 trials; after a guard refusal it changed the patch every time (7 of 7).
- **End-to-end scores are mostly noise at this scale.** On the same 24 tasks the same agent scored 14, 15, 18 and 19 across four runs. A paired measure (below) is needed.
- **Spec v2 cut false alarms on correct agent patches from 47% to 14%,** at a cost in recall.
- **Refusing only on details the text states** (an offline re-score) keeps every repair and avoids both harms: net +5 instead of +3. This is in-sample and still needs a fresh test.
- **SWE-bench Pro:** the V1 (52%) vs V2 (93%) gap comes from the task text: V1's hidden tests expect details its text never states.

![Paired before/after](figures/fig5_paired_rescue_break.png)

*Main result. Each refused trial is graded at the refusal and at the end. (a) Refusals that hit a failing patch and ended with a passing one. (b) Refusals that hit a passing patch and ended with a failing one. Whiskers: Wilson 95% CI. ho24b was run twice with the guard, so not all trials are independent.*

---

## How the guard works

![Guard pipeline](figures/fig3_guard_pipeline.png)

| Component | What it does |
|---|---|
| **Specification** (per task) | Written by a Claude Code subagent from the task text and the starting repository only. A list of atomic requirements, each with the quoted sentence, a kind (explicit / implied / ambiguous), a category, and a bash **probe**. A probe exits 0 if the requirement holds, 1 if it is violated, 2 if it has no information. Plus a regression check over the repository's existing tests |
| **Validation** (`validate_spec.py`) | Probes must fail or give no information on the unmodified repository. v2 adds: a smoke probe R0 that must fail on the base repo, 3 base regression runs intersected, and a mock implementation every probe must pass |
| **Gate** (`mswea_guard.py`) | At the agent's submission it runs the probes and the regression check in the agent's container (the spec is hidden from the agent), calls the Lean binary, and accepts or refuses. At most 1 refusal per task |
| **Decision procedure** (`guards/lean/GuardPolicy.lean`) | Lean 4.20, core library only. Decides which observations may block under a named policy. Compiled to a native binary that runs in the task container |
| **Refusal message** | For each blocking requirement: the quoted sentence, the precise requirement, and the probe's expected-vs-observed output |
| **Control arm** | Same gate and same cap, but a generic "re-check every requirement" refusal. This isolates the content of the refusal |

### The Lean predicates

```lean
/-- `r` is a violation that by itself justifies refusing the submission under policy `p`. -/
def blocking (p : Policy) (r : ReqResult) : Bool :=
  r.outcome == .violated && p.blocksKind r.kind && r.category != .process

def decide (p : Policy) (rep : Report) : Decision :=
  if rep.rejections ≥ rep.maxRejections then .accept "rejection cap reached" (advisory p rep)
  else if reasons p rep = [] then .accept "checks passed" (advisory p rep)
  else .refuse (reasons p rep) (advisory p rep)
```

**Policies:**
- `explicit_only`: only explicit requirements block.
- `default`, used in all live runs: explicit and implied requirements block, plus regressions of ≤ 20 tests.
- `strict`: everything blocks.

A violated requirement that doesn't block is shown to the agent as an advisory.

**Proved theorems:**

| Theorem | Guarantee |
|---|---|
| `refuse_sound` | Every refusal cites at least one reason, and every reason is real evidence |
| `refuse_complete` | A refusal names every blocking requirement |
| `no_violation_accepts` | "Could not evaluate" is never evidence |
| `cap_respected` | The refusal cap is never exceeded |
| `default_ambiguous_never_blocks` | Ambiguous requirements never block under `default` |
| `process_never_blocks` | Process instructions never block, under any policy |
| `explicitOnly_le_default`, `default_le_strict` | The policies are monotone |

On malformed input the binary exits 3 and the gate accepts. The guard fails open, so a bug in it can never block a correct submission.

### The guards we wrote

| | ho24 (spec v1) | ho24b (spec v2) |
|---|---|---|
| Specifications | 24 | 24 |
| Requirements | 458 | 407 |
| Requirements with an executable probe | 368 | 316 |
| Kind: explicit / implied / ambiguous | 364 / 42 / 52 | 312 / 27 / 68 |
| Pinned details, each with where the text pins it | — | 796 |

The probes include:
- exact-output checks of stated formats;
- table-driven checks over every form the text lists;
- differential checks with a new option on vs off;
- bounded-time checks for "returns immediately" rules.

---

## Experiments and results

### 1. SWE-bench Pro: is the baseline trustworthy?

The first baseline (90% on 50 Python tasks) was inflated for two reasons:
- The agent container had network access, and in 31 of 50 runs the agent fetched the upstream fix.
- V2 task data was graded with V1 test scripts.

After fixing both (offline sandboxes, official graders), the scores were 93.2% on V2 (179/192) and 52.1% on V1 (25/48).

![SWE-bench Pro](figures/fig1_swebench_pro_v1_v2.png)

- The V1 and V2 graders agree on 24/26 tasks.
- Patches written from V2 text pass the **V1** grader on 24/26 tasks; patches written from V1 text pass on 12/26.
- On V1, the agent solves 71% of tasks whose text names every identifier the tests use, against 19% of the others (p = 0.002).
- So V1 failures mostly come from unstated hidden-test details, which no text-based guard can fix. This led us to DeepSWE.

### 2. DeepSWE baseline: what do failures look like?

DeepSeek-V4.1-Flash solved **17/24** tasks on the dev24 subset (Wilson 95% CI 51–85%, $2.21). The grader was validated: reference solutions 24/24, empty patch 0/24.

![dev24 near-misses](figures/fig2_dev24_near_misses.png)

- **All 7 failures are near-misses** (≥ 95% of hidden tests pass).
- 3–5 of them break a rule the text **states** (class A) or **implies** (B), which makes them guardable in principle. In one case the agent saw its own check fail and weakened the check.
- 2 are not settled by the text (C).

### 3. Held-out tests of the guard

**Protocol:**
- Build on dev24, then test on held-out sets ho24 and ho24b (24 tasks each).
- The prompt, specs and policy were frozen before any held-out result was seen.
- One trial per task.

![End to end](figures/fig4_end_to_end.png)

| Set | Baseline | Control (generic refusal) | Guarded |
|---|---|---|---|
| ho24 (spec v1) | 19/24 | 13/24 | 20/24 |
| ho24b (spec v2) | 14/24 | 19/24 | 15/24, 18/24 (two runs) |

End-to-end differences are within run-to-run noise.

**The paired before/after measure** removes that noise:
1. Replay each refused trial's commands in a fresh container up to the refusal.
2. Grade that patch with the benchmark's own grader.
3. Compare it with the final reward.

A replay counts only if it also reproduces the graded final patch.

| Arm | Measurable refusals | Failing at refusal → **rescued** | Correct at refusal → **broken** | Net |
|---|---|---|---|---|
| Guard v1 (ho24) | 12 | 4 → 3 | 8 → 1 | +2 |
| Guard v2 (ho24b, run 1) | 8 | 5 → 2 | 3 → 1 | +1 |
| Guard v2 (ho24b, run 2) | 7 | 4 → 2 | 3 → 0 | +2 |
| **Guard, all runs** | **27** | **13 → 7** | **14 → 2** | **+5** |
| Control (ho24) | 23 | 12 → 1 | 11 → 0 | +1 |
| Control (ho24b) | 21 | 3 → 0 | 18 → 0 | 0 |
| **Control, both runs** | **44** | **15 → 1** | **29 → 0** | **+1** |

### 4. The guard as a classifier

![Classifier v1 vs v2](figures/fig6_classifier_v1_v2.png)

| | Spec v1 (ho24) | Spec v2 (ho24b) |
|---|---|---|
| Refusals that hit a failing patch | 4/12 | 5/8 |
| False alarms on correct agent patches | 9/19 = 47% | 2/14 = 14% |
| Failing agent patches caught | 3/5 | 3/10 |
| Reference solutions flagged | 19/24 | 20/24 |

**Why are reference solutions flagged so often?** Rough shares of the 52 probe fires on ho24b references:
- **~40%:** the reference itself deviates from the task text, and the hidden tests don't check that point.
- **~30%:** the probe over-reads, pinning a detail the text doesn't state.
- **~20%:** the probe uses an API differently than the reference does.

Hidden tests are a noisy ground truth for any text-derived check.

### 5. Offline re-score: refuse only on details the text states

![Policy re-score](figures/fig7_policy_rescore.png)

The 20 refusals of the first two guarded runs were re-scored. Each blocking reason was classified as *stated*, *inferred*, or a *confirmed regression*. A dropped refusal yields the patch at the refusal.

| Policy | Refusals | Rescued | Broken | Net |
|---|---|---|---|---|
| Observed (`default`) | 20 | 5 | 2 | +3 |
| Stated details + confirmed regressions | 14 | 5 | 0 | **+5** |
| Stated details only | 10 | 4 | 0 | +4 |
| `explicit_only` (writer's label) | 19 | 5 | 2 | +3 |

This is in-sample, and the classification was not blind to outcomes. The table is in `experiments/DeepSWE/guards/analysis/stated_details_rescore.md`.

---

## What we learned

1. **Measure the benchmark before the method.** A network leak and a grading mismatch inflated the first numbers. Underspecified task text, not the agent, explained the rest of the V1/V2 gap.
2. **The content of a refusal is what helps.** Concrete, checkable evidence (input, expected, observed) gets acted on. A generic "re-check" is often ignored.
3. **Precision matters more than recall, and harm comes from over-reading.** Every observed harm came from a probe pinning a detail the text doesn't state. Design rule: *block only on stated details*; everything else is an advisory.
4. **Use paired measurement.** With n = 24 and one trial per task, end-to-end scores swing by 5 tasks. Grading the same trajectory at the refusal and at the end needs no extra model calls.
5. **What Lean bought.** The decision logic is small and its properties are proved. The errors we found were all in the probes (wrong expected values, over-reading) and the plumbing (one test-ID parsing bug), never in the decision procedure.

**Issues encountered along the way:**
- **SWE-bench Pro harness:** network leaks, a grader mismatch, patches corrupted by output truncation, new files dropped by `git add -u`, a full disk that crashed Docker, and an API balance that ran out mid-run.
- **Cluster:** ARM-only nodes vs amd64-only task images, two serving-config bugs, jobs abandoned when the laptop slept, and multi-day GPU queue waits. No self-hosted 27B benchmark run completed.
- **Guarding experiment:**
  - Claude usage limits during spec writing.
  - Probe bugs: a wrong expected value, and a failed precondition reported as a violation.
  - Regression test IDs that contained dates or pointer addresses.
  - A Unicode line-separator (U+0085) bug in test-ID parsing, fixed in gate v2.1.
  - A control-arm result that looked harmful but turned out to be noise.

---

## Limitations and next steps

**Limitations:**
- Small samples: 48 held-out tasks, one trial per task per run. The confidence intervals are wide.
- One model and one scaffold.
- The failure classifications and the stated/inferred labels are one annotator's.
- The offline re-score is in-sample.

**Next steps:**
- Add a per-detail `stated`/`inferred` flag to the Lean policy, and test "stated details only" on fresh tasks.
- Validate probes against a second, independent mock.
- Study the failures v2 missed.
- Run more trials per task.
- Compare Qwen3.8-27B with LAR-27B once a reliable GPU host is available.

---

## Repository layout

| Path | What |
|---|---|
| `figures/` | Figures above; `make_figures.py` regenerates them (numbers hard-coded from the results files) |
| `experiments/DeepSWE/guards/lean/GuardPolicy.lean` | The Lean decision procedure and proofs |
| `experiments/DeepSWE/mswea_guard.py`, `pier_ext_guard.py`, `test_guard_unit.py` | The submission gate (modes `off`, `control`, `guard`) and its unit tests |
| `experiments/DeepSWE/guards/` | Spec-writer prompts (v2–v4.2), specs and probes (`specs_frozen_ho24`, `specs_frozen_ho24b`), tools (`validate_spec.py`, `policy_eval.py`, `replay_traj.py`, `regrade_pre.py`), `ANALYSIS.md`, and `analysis/` |
| `experiments/DeepSWE/results/` | `RESULTS.md`, per-task CSVs, and a raw-run archive of the dev24 runs |
| `experiments/DeepSWE/deltaai/` | vLLM serving of Qwen3.8-27B / LAR-27B on a Slurm GPU cluster, with a tunnel to the laptop sandboxes. Cluster names are placeholders (`YOUR_ACCOUNT`, `YOUR_PROJECT`, `YOUR_NCSA_USER`) |
| `experiments/DeepSWE/mswea_compaction.py` | Context compaction for mini-swe-agent |
| `experiments/SWE_bench_pro/` | SWE-bench Pro harness, V1/V2 graders, `V1_V2_ANALYSIS.md` |
| `patches/` | A one-file fix to the AgentSPEX executor (orphan tool messages after rejected tool calls) |

## Building and running

**Lean guard** (Lean 4.20.0, no Mathlib):

```bash
cd experiments/DeepSWE/guards/lean
lean GuardPolicy.lean -c GuardPolicy.c   # type-checks the proofs and emits C
leanc GuardPolicy.c -o guard_decide      # native binary; build inside a task image for the Linux x86-64 gate
```

The gate writes one record per line to the binary's stdin (`policy default`, `req R5 explicit new_behavior fail violated`, `newfail <test id>`, …) and reads back `DECISION accept|refuse`, `REASON`, `REGRESSION` and `ADVISORY` lines.

**Experiments:**
- Benchmark: [DeepSWE v1.1](https://github.com/datacurve-ai/deep-swe) through Pier (`datacurve-pier`) with mini-swe-agent 2.4.6. Task data is not included here.
- Model: `deepseek/deepseek-flash`. Put `DEEPSEEK_API_KEY` in a local `.env` (never committed).
- Baseline: `experiments/DeepSWE/run_agent.sh <subset.txt> <job> deepseek/deepseek-flash 2`
- Guarded: `SET=<set> GUARD_POLICY=default experiments/DeepSWE/run_guarded_batch.sh <batch> <tasks...>`
- Control: `GUARD_MODE=control GUARD_MAX_REJECTIONS=1 experiments/DeepSWE/run_agent.sh ...`
- Paired measure: `guards/tools/replay_traj.py <job dirs>`, then `guards/tools/regrade_pre.py <jobs>`

Some scripts contain absolute paths from the original machine and need adjusting.

Specs and probes were written by Claude Code subagents that could read only the task text and the starting repository. Hidden tests and reference solutions were used only for evaluation.
