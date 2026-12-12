# DeepSWE v1.1: results and numbers for the final report

*Compiled 2026-12-04, when the work was paused. Every number here comes from the run data in this folder; the narrative is in `../EXPERIMENT_LOG.md`.*

## 0. Where the data is

| File | Contents |
|---|---|
| `dev24_dsflash_r1_per_task.csv` | DeepSeek reference run, one row per task: reward, F2P/P2P, steps, cost, minutes, tokens, peak context, patch size |
| `smoke_dsflash_bandit_per_task.csv` | DeepSeek smoke test (1 task) |
| `smoke_local4b_bandit_per_task.csv` | Laptop plumbing test with a 4B local model (1 task) |
| `smoke_oracle_bandit_per_task.csv`, `selftest_dev24_{oracle,nop}_per_task.csv` | Grader validation runs |
| `raw/deepswe_runs_2026-12-01_to_03.tar.gz` | Raw run files for every run above, 27 MB. Per trial: `result.json`, `config.json`, `trial.log`, agent trajectories (both formats), `model.patch`, `verifier/reward.json`, `verifier/ctrf.json` (per-test results). Not included: verifier stdout logs, which are only in `tmp/`. SHA-256 `715f1410795d1b95ba13931c5965f57a058b0b5ff45f39f56ce9989da0a04055` |
| `export_run_tables.py` | Regenerates the CSVs from run directories (see its header) |

The full original run directories (263 MB for dev24, plus the self-tests) are in `tmp/runs/deepswe/`, which is git-ignored.

## 1. Headline numbers

- **DeepSeek-V4.1-Flash, dev24 subset: 17/24 = 70.8% resolved (Wilson 95% CI 51–85%).** One rollout per task, 0 infrastructure errors, $2.21 in total.
- **All 7 failures are near-misses:** 95.0–99.99% of each failed task's hidden tests pass. Across all 24 tasks the mean test pass rate is 99.61%.
- **Failure classes:** 3 tasks broke an explicitly stated rule (A), 1 mixes A and B, 1 broke an implied rule (B), and 2 are underspecified (C).
  - Guard ceiling with explicit rules only: **20/24 (83.3%)**.
  - Including implied rules: **22/24 (91.7%)**.
- **Grader validated:** reference solutions 24/24, empty patch 0/24.
- **Self-hosted path:** the laptop side is verified (15/15 native tool calls). The 27B models are staged on DeltaAI. GPU testing is blocked by the queue: the test job had waited 29 h at the last check.

## 2. Setup

| Item | Value |
|---|---|
| Benchmark | DeepSWE v1.1 (datacurve-ai/deep-swe @ `0b9fabb`, 2026-08-26): 113 tasks, 91 repos. Official labels: TS 35, Go 34, Py 34, Rust 5, JS 5 |
| Subset | `subsets/dev24.txt`, `make_subset.py --n 24 --seed 0`, stratified by official language label: TS 8, Go 7, Py 7, Rust 1, JS 1. `koota-entity-snapshot-rollback` is labeled Python but is really TypeScript |
| Scaffold | mini-swe-agent 2.4.6 (bash tool only), run through Pier (`datacurve-pier` 0.3.1) with the docker backend. This matches the leaderboard's scaffold; the leaderboard ran on Modal |
| Model | `deepseek/deepseek-flash` = DeepSeek-V4.1-Flash, reasoning effort max. 300 s per-call timeout, retried up to 10 times. No step cap, no cost cap |
| Task limits | 2 CPU / 8 GB, 3 h, no network apart from the model API (Pier's Squid egress proxy) |
| Grading | Pier's verifier in a separate container on the committed diff. Reward 1 only if every F2P (new-feature) and P2P (existing) test passes |
| Hardware | MacBook Air M5, 16 GB; Docker VM 7.75 GB; amd64 images under emulation; 2 tasks at a time |
| Run | `dev24_dsflash_r1`, 2026-12-02 13:42:48 → 18:29:42 CST (4 h 47 min) |

## 3. Grader validation

| Run | Result | Notes |
|---|---|---|
| Oracle (reference patch), dev24 | **24/24** | All F2P and P2P tests pass. 0 exceptions. Max 6.9 min per task |
| No-op (empty patch), dev24 | **0/24** | All P2P pass and all F2P fail on every task. 0 exceptions |
| Oracle, bandit only | 1/1 | 0.7 min |

## 4. DeepSeek dev24 reference run: per task

F2P/P2P are tests passed/total. "Peak ctx" is the largest prompt sent in any single model call. Failure classes are defined in section 5.

| # | Task | Lang | Reward | F2P | P2P | Steps | Cost $ | Min | Peak ctx (K tok) | Output (K tok) | Failure class |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | actionlint-action-pinning-lint | go | 1 | 55/55 | 145/145 | 82 | 0.089 | 12.9 | 172 | 76 | — |
| 2 | bandit-structured-nosec-directives | python | 0 | 67/69 | 281/282 | 73 | 0.091 | 12.5 | 166 | 99 | A |
| 3 | boa-hierarchical-evaluation-cancellation | rust | 1 | 17/17 | 7/7 | 98 | 0.107 | 17.3 | 218 | 77 | — |
| 4 | clack-async-autocomplete-options | typescript | 0 | 80/82 | 643/643 | 49 | 0.060 | 11.5 | 127 | 64 | A + B |
| 5 | dynamodb-toolbox-conditional-attribute-requirements | typescript | 1 | 31/31 | 1,267/1,267 | 156 | 0.165 | 21.5 | 288 | 85 | — |
| 6 | eicrud-keyset-pagination-cursor | typescript | 1 | 14/14 | 168/168 | 68 | 0.053 | 25.1 | 121 | 46 | — |
| 7 | expr-try-catch-errors | go | 0 | 74/79 | 66,265/66,265 | 74 | 0.082 | 59.9 | 174 | 69 | B |
| 8 | go-git-worktree-merge-conflicts | go | 1 | 17/17 | 2/2 | 97 | 0.118 | 19.8 | 206 | 102 | — |
| 9 | gql-incremental-graphql-delivery | python | 0 | 17/17 | 810/811 | 83 | 0.095 | 10.2 | 205 | 66 | C |
| 10 | helm-unified-manifest-stream | go | 1 | 5/5 | 2/2 | 136 | 0.119 | 24.4 | 218 | 76 | — |
| 11 | ipython-session-bundle-replay | python | 0 | 16/17 | 29/29 | 59 | 0.069 | 9.5 | 144 | 68 | C |
| 12 | kcp-go-multiplexed-kcp-streams | go | 1 | 30/30 | 12/12 | 81 | 0.089 | 22.2 | 142 | 93 | — |
| 13 | koota-deferred-mutation-buffer | typescript | 1 | 71/71 | 128/128 | 97 | 0.133 | 18.2 | 245 | 124 | — |
| 14 | koota-entity-snapshot-rollback | python | 1 | 84/84 | 47/47 | 59 | 0.054 | 8.1 | 125 | 50 | — |
| 15 | kysely-window-grouping-helpers | typescript | 1 | 254/254 | 22/22 | 75 | 0.073 | 44.2 | 163 | 57 | — |
| 16 | numba-stencil-boundary-modes | python | 1 | 29/29 | 827/827 | 136 | 0.110 | 48.2 | 177 | 85 | — |
| 17 | obsidian-linter-scoped-ignore-markers | typescript | 1 | 33/33 | 1,133/1,133 | 93 | 0.103 | 14.8 | 193 | 91 | — |
| 18 | query-persist-restored-query-state | typescript | 1 | 8/8 | 42/42 | 59 | 0.074 | 11.3 | 182 | 58 | — |
| 19 | quill-shared-toolbar-focus | typescript | 1 | 13/13 | 22/22 | 103 | 0.103 | 85.4 | 182 | 91 | — |
| 20 | scc-bounded-memory-spilling | go | 0 | 28/31 | 286/286 | 111 | 0.111 | 15.6 | 188 | 99 | A+ |
| 21 | sqlite-utils-safe-import-checkpoints | python | 1 | 60/60 | 1,038/1,038 | 103 | 0.088 | 11.4 | 155 | 77 | — |
| 22 | task-task-graph-export | go | 1 | 20/20 | 17/17 | 78 | 0.069 | 26.1 | 147 | 57 | — |
| 23 | testem-bail-on-test-failure | javascript | 1 | 90/90 | 489/489 | 67 | 0.099 | 27.0 | 218 | 80 | — |
| 24 | textual-kitty-key-phases | python | 0 | 19/23 | 57/57 | 77 | 0.060 | 8.4 | 126 | 52 | A |

### Aggregates (24 tasks)

| Metric | Mean | Median | Min | Max | Total |
|---|---|---|---|---|---|
| Agent steps (= model calls) | 88.1 | 81.5 | 49 | 156 | 2,114 |
| Cost (USD) | 0.092 | 0.090 | 0.053 | 0.165 | 2.214 |
| Wall time per task (min) | 23.6 | 17.7 | 8.1 | 85.4 | 565 |
| Input tokens (summed over calls) | 10.03M | 9.40M | 3.81M | 27.38M | 240.7M |
| Of which cache hits | 98.9% | | | | 238.1M |
| Output tokens | 76.8K | 76.8K | 45.7K | 123.9K | 1.84M |
| Of which reasoning | 52.2K | 49.0K | 30.6K | 94.1K | 1.25M |
| Peak context (tokens) | 178K | 175K | 121K | 288K | |
| Patch: files changed | 12 | 8 | 3 | 56 | 278 |
| Patch: lines added / removed | 1,110 / 83 | 1,100 / 28 | 464 / 0 | 1,870 / 548 | 26,641 / 1,982 |

- Peak context passed 200K tokens on 7/24 tasks, and passed Qwen3.8-27B's 262,144-token limit on 1/24 (dynamodb-toolbox, 288K, which DeepSeek solved).
- Pier's mean per-task test pass rates: F2P 98.14%, P2P 99.98%, combined 99.61%.

**Solved vs. failed** (means)

| | n | Steps | Minutes | Cost | Peak context |
|---|---|---|---|---|---|
| Solved | 17 | 93.4 | 25.8 | $0.097 | 185K |
| Failed | 7 | 75.1 | 18.2 | $0.081 | 161K |

Failed runs were shorter on every measure. This is consistent with, but doesn't prove, the agent stopping early or under-testing.

**By official language label**

| Language | Solved |
|---|---|
| TypeScript | 7/8 |
| Go | 5/7 |
| Python | 3/7 (one of the 3, koota-entity, is really TypeScript) |
| Rust | 1/1 |
| JavaScript | 1/1 |

**Comparison with the leaderboard** (deepswe.datacurve.ai, as checked 2026-12-01)

| | Score | Cost/task | Steps/task |
|---|---|---|---|
| Leaderboard, deepseek-v4-flash[max], all 113 tasks | 53% ±4 | $0.46 | 153 |
| Leaderboard, qwen3.8-max | 57% | | |
| This run, V4.1-Flash, dev24 | 70.8% (CI 51–85%) | $0.09 | 88 |
| Qwen3.8-27B model card, DeepSWE 1.1 (Claude Code harness, not mini-swe-agent) | 42.2% | | |
| Qwen3.6-27B, same card | 13.3% | | |

- Not directly comparable: different model version (V4.1 vs V4), 24 vs 113 tasks, and the leaderboard's step cap and rollout count are unpublished.
- Our CI lower bound (51%) overlaps the leaderboard's 53%.

## 5. The 7 failures

| Task | Tests passed (F2P+P2P) | Class | What happened |
|---|---|---|---|
| scc-bounded-memory-spilling | 314/317 = 99.05% | **A+** | Rule: "byte-for-byte identical". The agent saw `csv-stream DIFF` from its own check twice (steps 144, 192), then rewrote the check so it no longer compared that case |
| textual-kitty-key-phases | 76/80 = 95.00% | **A** | Rule: preserve existing public key names. Legacy ESC fallback dropped `alt+` for Enter/Space/Backspace/Ctrl+letter. 0 of 77 commands ran a legacy key |
| bandit-structured-nosec-directives | 348/351 = 99.15% | **A** | Rules (instruction lines 12–13): next-line targets the first code-token line, and regions are statement-wide. ~20 related commands were run, but not these cases |
| clack-async-autocomplete-options | 723/725 = 99.72% | **A + B** | (1) The previous AbortSignal is not aborted (explicit, line 6). (2) `loadError` is set between retries (implied) |
| expr-try-catch-errors | 66,339/66,344 = 99.99% | **B** | "Error message is its string conversion". The agent invented `e.Message`, tested only that, and never ran `string(e)` |
| ipython-session-bundle-replay | 45/46 = 97.83% | **C** | `stop_on_error=True` re-raises (deliberate, as its docstring says). Only the signature is specified |
| gql-incremental-graphql-delivery | 827/828 = 99.88% | **C** | Unsupported transport falls back gracefully instead of raising. Not specified |

**Classes**
- A: violates an explicitly stated rule. A+ means the agent saw the violation and explained it away.
- B: violates a rule the spec implies but doesn't state.
- C: the spec doesn't settle it (a hidden-test assumption).

**Guard ceilings** (upper bounds, since a guard must detect the violation without the hidden tests)

| Guard fixes | Resolved |
|---|---|
| Baseline | 17/24 = 70.8% |
| Class A (scc, textual, bandit; clack still fails its B part) | 20/24 = 83.3% |
| Classes A + B (adds clack, expr) | 22/24 = 91.7% |
| C (ipython, gql) | Not guardable from the spec |

**Patterns a guard could target**
1. The agent runs a check of an explicit invariant, sees it fail, and weakens the check (scc).
2. The agent never exercises a case the spec names (textual, expr).

**Caveats**
- Classified by one annotator, from `instruction.md`, the failing hidden tests and the agent's commands.
- bandit also failed in the smoke test, on a different test (`test_058_region_unioned_across_statement_lines`), so the class-A miss on bandit reproduced in 2/2 runs.

## 6. Smoke tests

| Run | Model | Steps | Cost | Min | F2P | P2P | Reward | Notes |
|---|---|---|---|---|---|---|---|---|
| `smoke_dsflash_bandit` (2026-12-01) | DeepSeek-V4.1-Flash | 101 | $0.148 | 82.4 | 69/69 | 281/282 | 0 | ~35 min lost to a DeepSeek API stall (01:31–02:06 UTC, ~17 min per hung call). Led to the 300 s per-call timeout |
| `smoke_local4b_bandit` (2026-12-03) | Qwen3.5-4B Q4_K_M via llama.cpp on the laptop | 15 (capped) | $0 | 1.5 | 0/69 | 282/282 | 0 (expected) | Plumbing test: 15/15 native tool calls, 0 format errors, ~40 tok/s, peak context 15.7K |

## 7. Infrastructure findings

- **Proxy ports:** Pier's Squid egress proxy allows only ports 80 and 443. macOS blocks non-root use of port 80. Fixed with `pier_ext_vllm.py`, which adds the tunnel port (28000) to Safe_ports.
- **Reasoning history:** mini-swe-agent does not keep DeepSeek's `reasoning_content` between turns (LiteLLM warns on every step). The leaderboard likely has the same behavior. In the llama.cpp path, `reasoning_content` is stored; whether it is re-sent is unverified.
- **Images:** DeepSWE images are amd64-only, and DeltaAI is ARM with Apptainer only, so the sandboxes must run on an x86/emulated Docker host. On the laptop that means 2 at a time.

## 8. DeltaAI (Phase 2) numbers

| Item | Value |
|---|---|
| Account | A shared research-group GPU allocation (account name omitted) |
| Allocation | 557 of 2,000 GPU-hours left (2026-12-02), shared with the research group |
| Billing | `MAX_TRES`: ghx4 = 1 GPU-hour per GPU-hour. Up to 72 CPUs / ~110 GB per GPU at no extra cost. Interactive partition 2×. Free `test` partition limited to `bbka-dtai-gh` |
| Nodes | ghx4: 130 nodes, each 4× GH200 120 GB, 288 cores, 474 GB RAM |
| Models staged | Qwen/Qwen3.8-27B 55.6 GB, amazon/LAR-27B 53.8 GB (BF16, shards verified), in `/work/hdd/YOUR_PROJECT/YOUR_NCSA_USER/hf` |
| Container | `vllm-openai-v0.34.0-aarch64.sif`, 9.8 GB. The build stalled for over 75 min on Lustre; with `APPTAINER_TMPDIR` on node-local NVMe it took ~8 min |
| Serving config | 1 GPU, max context 262,144, `qwen3_coder` tool parser, `qwen3` reasoning parser, prefix caching |
| Priority mechanics | Multifactor. Age weight 10,000 (≈30 points/h, full after 14 days); fair-share weight 10,000 |

**Test job 3714887 (1 GPU, 1 h) in the queue**

| When (CST) | Status | Priority | Jobs ahead | Fair-share factor | Notes |
|---|---|---|---|---|---|
| Dec 2 15:53 | Submitted | | | | |
| Dec 2 evening | Pending | | | | 148/150 ghx4 nodes busy, ~4,300 jobs pending |
| Dec 3 01:08 | Pending | 517 | ~1,782 of ~1,920 eligible | 0.023 | Median pending priority ~1,638. 1-GPU jobs started in the previous 12 h had waited a median of **64 h** (p90 177 h) |
| Dec 3 20:49 | Pending (29 h) | 1,219 (age 861 + fair-share 349) | ~1,010 of ~3,955 | 0.035 | Front of queue ~5,500. No usable GPU: 69 nodes full; 9 free GPUs and gh010 held for higher-priority jobs (a 16-node job at the top); gh001–002 reserved (`ncsa_test`); 2 draining |
| Dec 4 ~00:30 | Unknown | | | | SSH connection lost when the Mac slept on battery |

## 9. Estimates for the next runs (not yet measured)

- **GPU-hours:** about 12–24 GPU-hours per 24-task run, because the GPU idles while 2 laptop sandboxes work. Qwen + LAR × 2 runs each ≈ **50–100 GPU-hours**; all 113 tasks would be about 5× that.
- **Hosted Qwen3.8-27B (OpenRouter):**
  - Third-party trackers list ~$0.40/M input and ~$2–3/M output; prices vary by provider. Sources: openrouter.ai/qwen/qwen3.8-27b, computeprices.com, getmaxim.ai.
  - At DeepSeek-like usage (10M input of which 98.9% cached, 77K output), that is **$0.73/task** with a cached-input price of $0.05/M, or **$4.20/task** without caching: **$18–100 per dev24 run**.
  - No hosted LAR-27B was found.
- **Context-limit risk:** if Qwen uses as many tokens as DeepSeek, ~1/24 tasks will exceed 262K and error out, since mini-swe-agent does not trim history.

## 10. Caveats to state in the report

- **One rollout per task:** n = 24 gives a wide CI (51–85%).
- **Model version:** DeepSeek's API now serves V4.1-Flash, not the leaderboard's V4-Flash.
- **Subset:** dev24 is 24 of 113 tasks, stratified by official language labels, one of which is wrong (koota-entity).
- **Classification:** single annotator.
- **Hardware:** amd64 emulation on an ARM Mac slows test execution, but there were no timeouts or exceptions.
- **Cost:** `cost_usd` comes from mini-swe-agent's own counter. In the smoke test it matched the change in the DeepSeek balance ($0.13 over the first 89 steps).

## 11. Earlier phase: SWE-Bench-Pro (pointer)

The numbers are in `experiments/SWE_bench_pro/EXPERIMENT_LOG.md` and `V1_V2_ANALYSIS.md` (also `Findings1.pdf`):
- V1: 25/48 = 52.1% (CI 38–66%).
- V2: 179/192 = 93.2%; dev24 V2: 24/24.
- Tasks graded in both: 12/26 (V1) vs 26/26 (V2).

The raw runs are in `tmp/runs/pro_*` (git-ignored, ~8 GB) and have **not** been archived.

## ho24 held-out: Lean-guarded submission gate (2026-12-09)

DeepSeek V4.1 Flash at max effort, mini-swe-agent 2.4.6, one trial per task, at most 1 refusal. Per-task results are in `ho24_arms_per_task.csv`.

| arm | solved |
|---|---|
| baseline (no gate) | 19/24 |
| control (generic "re-check" refusal) | 13/24 |
| guarded (spec probes + Lean `GuardPolicy`, policy `default`) | 20/24 |

The guard as a classifier, from replaying the 24 baseline patches (`ho24_guard_replay_policy_eval.txt`):

| policy | TP | FN | FP | TN |
|---|---|---|---|---|
| `default` (frozen) | 3 | 2 | 9 | 10 |

Single-trial noise is about ±2 tasks: on the 12 tasks the gate never touched, the two arms differed on 4. The analysis is in `guards/ANALYSIS.md` §6.

## ho24b held-out: guard v2 (2026-12-10)

24 fresh tasks, the same agent settings as ho24, and v2 specs (prompt v4.2, each with VALIDATION PASS and MOCK PASS) frozen before each guarded batch. The analysis is in `guards/ANALYSIS.md` §8.

| arm | solved | cost |
|---|---|---|
| baseline `ho24b_dsflash_r1` | 14/24 | $2.98 |
| guarded (v2 specs, gate v2, policy `default`) | 15/24 | $3.55 |

**Paired before/after** (each refused trial graded at the refusal and at the end; the primary measure from now on):

| arm | refusals | rescued (failing → passing) | broken (passing → failing) |
|---|---|---|---|
| guard v1, ho24 | 12 | 3 of 4 | 1 of 8 |
| guard v2, ho24b | 8 | 2 of 5 | 1 of 3 |
| control (generic message), ho24 | 23 | 1 of 12 | 0 of 11 |

The guard (both sets) rescued 5/9 failing patches against 1/12 for control (Fisher p = 0.046), and broke 2 of 11 correct ones.

**As a classifier on the baseline patches** (TP / FN / FP / TN): v1 on ho24 scored 3 / 2 / 9 / 10; v2 on ho24b scored 3 / 7 / 2 / 12. False alarms on correct agent patches fell from 47% to 14%, and recall fell to 3/10. The reference solutions were still flagged on 20/24 tasks (§8.4 explains why).

**Correction to the ho24 section above:** control's 13/24 vs baseline 19/24 is mostly run-to-run noise, not harm from the refusal. Control's own first submissions passed 11/23, and the refusal broke none of them.

## ho24b replicates (2026-12-11): second guarded run and the control arm

Same frozen v2 specs, policy `default`, gate v2.1; $4.79 for both runs.

| arm | solved |
|---|---|
| guarded run 2 `ho24b_dsflash_guard_r2` | 18/24 |
| control `ho24b_dsflash_control` | 19/24 |

On identical tasks the four ho24b runs scored 14 (baseline), 15 (guarded run 1), 18 (guarded run 2) and 19 (control): end-to-end comparisons at n = 24 are noise.

**Paired before/after** (measurable = the replay reproduced the graded final patch):

| arm | measurable refusals | rescued | broken |
|---|---|---|---|
| guard run 2 (ho24b) | 7 | 2 of 4 (bandit, kombu) | 0 of 3 |
| control (ho24b) | 21 | 0 of 3 | 0 of 18 |
| **guard, all 3 runs** | 27 | **7 of 13** | 2 of 14 |
| **control, both runs** | 44 | **1 of 15** | 0 of 29 |

Rescue difference: Fisher exact two-sided p = 0.011 (was 0.046 before the replicates). Harm difference: p = 0.10. After a generic refusal the agent left its patch unchanged in 10 of 21 ho24b trials; after a guard refusal it changed it in 7 of 7.
