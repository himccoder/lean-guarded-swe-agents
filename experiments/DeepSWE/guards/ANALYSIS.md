# What guards to write: analysis on the build set (dev24), 2026-12-09

Inputs:
- the dev24 DeepSeek reference run (17/24; failure taxonomy in EXPERIMENT_LOG §5);
- the ho24 control arm (aggregate only);
- replays of the dev24 agent patches through the specs and the Lean decision procedure (`tools/policy_eval.py`).

No per-task ho24 result was used.

## 1. What the failures look like (dev24, DeepSeek V4.1 Flash, mini-swe-agent)

All 7 failures are near-misses: ≥ 95% of hidden tests pass, but DeepSWE scores all-or-nothing.

| class | tasks | what a guard needs to see |
|---|---|---|
| A: violates an explicitly stated rule | scc (A+: saw the violation and explained it away), textual, bandit, clack (1 of 2) | a probe of that explicit rule, *in the combination the agent didn't try* (sorted + bounded, legacy ESC + modifiers, multi-line statements, the initial fetch) |
| B: violates a rule the text implies | expr, clack (2 of 2) | a probe of the implied rule (string conversion of the error value; field state between retries) |
| C: the text doesn't settle it (hidden-test assumption) | ipython, gql | not guardable from the text. At most an *advisory* listing the readings |

Two cross-cutting patterns:
1. The agent **never exercised the case** the text names (textual ran 0 legacy-ESC commands; expr never ran `string(e)`).
2. The agent **ran the check, saw it fail, and weakened the check** (scc). A probe the agent cannot edit removes that escape route.

## 2. What a refusal costs (ho24 control arm)

The control arm refuses every first submission with a generic "re-check every requirement" message. Everything else is the same as the baseline.

**ho24 baseline 19/24 vs control 13/24** (−6 tasks; cost $2.34 → $5.21).

> **Correction (2026-12-10, §8.2):** the paired before/after measurement shows that the −6 is mostly run-to-run noise. The control arm's own first submissions passed only 11 of 23 (measurable ones), and the generic refusal broke none of the 11 correct ones. The rules below still hold for a *targeted* refusal: a guard refusal broke 2 of 11 correct patches (§8.2). But 'a generic refusal costs 6 tasks' is not supported.

A refusal is not free. A non-specific one makes the agent rework code that was already correct. So:
- **Precision matters more than recall.** A guard should refuse only on concrete, checkable evidence, and the message must say exactly what is wrong (input, expected, observed). It must not be a generic "check again".
- **Ambiguous readings must not block.** Forcing one reading of an ambiguous sentence is a coin flip with a known cost. They are shown as *readings to choose from* (Ricky's 12-04 suggestion), and only alongside a refusal that something else caused.
- **"Could not evaluate" is never evidence.** A probe that crashes, times out or can't build is ignored.
- **At most one refusal**, the same cap as the control arm. So guarded vs control isolates the *content* of the refusal.

## 3. The guard that follows from this

| layer | what | why |
|---|---|---|
| requirement probes (bash, per task, written by a stronger model from instruction.md + repo only) | one executable check per atomic requirement, classified explicit / implied / ambiguous; combinations and preserve-behavior rules first | classes A and B; pattern 1 (the probe exercises the case the agent skipped) |
| regression evidence | the repo's existing tests that passed on base and fail now (`regression.sh`) | P2P failures (bandit smoke run 281/282, gql 810/811): breaking existing behavior silently |
| decision procedure (Lean, `lean/GuardPolicy.lean`) | which observations may block, under a named policy; proved sound, complete, cap-respecting, never blocking on no-info, ambiguous or process items | keeps the guard's behavior a small, verified, auditable function instead of ad-hoc glue |
| refusal message | per blocking requirement: the quoted sentence, the precise requirement, the probe's observed-vs-expected lines; regressions by test id; ambiguous violations as non-required readings | give the agent actionable, specific information, unlike the control arm |

Policies, ordered by strictness (monotonicity proved in Lean):
- `explicit_only`: only explicit-requirement probes block.
- `default`: explicit + implied probes block, plus regressions when ≤ 20 tests (more reads as a deliberate behavior change or a broken build).
- `strict`: every violated probe blocks, ambiguous ones included, and regressions of any size.

## 4. Replay of the dev24 agent patches (build set)

The guard sees the agent's patch at its first submission. In the reference run that patch is the final patch.

dev24 specs finished by 06:00: textual, actionlint, bandit and scc. A Claude usage limit (02:00–06:00) stopped clack, sqlite-utils and kysely.

| task | hidden | explicit_only | default | strict | blocking reasons (default) |
|---|---|---|---|---|---|
| textual-kitty-key-phases | fail | REFUSE (TP) | REFUSE (TP) | REFUSE (TP) | R13 shifted_key, R21 legacy metadata; advisory R19 = the reading the hidden tests check (alt+ names) |
| bandit-structured-nosec-directives | fail | REFUSE (TP) | REFUSE (TP) | REFUSE (TP) | R13 next-line over grouping/ellipsis lines (the hidden-test failure) |
| scc-bounded-memory-spilling | fail | REFUSE (TP) | REFUSE (TP) | REFUSE (TP) | R8/R9/R11 bounded csv-stream ≠ unbounded with --sort (the exact hidden-test failure the agent explained away) |
| actionlint-action-pinning-lint | pass | accept (TN) | accept (TN) | accept (TN) | none |

All three class-A failures that were replayed are caught, each by a probe of the exact rule the hidden tests check. The one solved task replayed gives no false alarm.
- The sample is small, and it doesn't separate the policies: they agree on all 4.
- Git-state requirements ("work on a new branch, commit everything") are categorized `process` in every spec, so they never block (theorem `process_never_blocks`).

## 5. Policy decision for the held-out run (frozen 2026-12-09 06:05, before any guarded ho24 result)

**`default`**: explicit and implied probes block; regressions block when ≤ 20 tests; ambiguous probes are advisory only; process items never block. At most 1 refusal.
- The dev24 replays don't separate the three policies (§4), so the choice follows §2.
- Blocking on ambiguous readings (`strict`) would force one reading of an unclear sentence, at the cost of a refusal shown by the control arm.
- `explicit_only` would give up class B (implied rules: expr, clack's loadError). That's 2 of the 7 dev24 failures.

## 6. Held-out results (ho24), written 2026-12-09 11:45, after all 24 ho24 specs were frozen (`guards/specs_frozen_ho24/`)

Spec writers: Opus for 4 tasks (adaptix, wasmi, arktype, wazero), Sonnet for 20 (two Claude usage-limit cut-offs overnight).

### 6.1 End-to-end: the three arms (DeepSeek V4.1 Flash, max effort, one trial each, all 24 ho24 tasks)

| arm | solved | note |
|---|---|---|
| baseline (no gate) | 19/24 | |
| control (generic refusal, cap 1) | 13/24 | loses 7 of the 19 baseline solves, gains 1 (python-statemachine) |
| **guarded (`default`, cap 1)** | **20/24** | refused 12 times, accepted 12 at once |

- **On the 12 tasks accepted at once,** the guard did nothing, yet baseline and guarded still differ on 4 of them (2 flips each way). That puts single-trial noise at about ±2 tasks, so **20 vs 19 is not a measurable improvement. What the data does support is that the guard does not cost what a generic refusal costs** (20 vs 13).
- **On the 12 tasks the guard refused:**
  - The 3 tasks the baseline failed (arktype, optique, python-statemachine) were all solved in the guarded arm. Each refusal named the violated rule: arktype R15, a recursive `$ref` crash; optique R10/R11; python-statemachine R1–R7.
  - Of the 9 tasks the baseline solved, the guarded arm solved 7. opa was refused on 3 lost `TestRunServerUploadPolicy` cases; this is unclassified, possibly a timing flake (the check took 426 s under emulation), and it was solved anyway. It lost happy-dom-deterministic (refused on regressions in tests the task replaces) and prometheus (refused on R4 exact-precision; the second attempt broke the huge-magnitude hidden test).

### 6.2 The guard as a classifier: the 24 ho24 baseline patches replayed through the frozen specs

Script `tools/replay_report.py --run`, then `tools/policy_eval.py` (`tmp/guard_eval/policy_eval_ho24_base.txt`). The hidden-test result is the ground truth: 19 pass, 5 fail.

| policy | TP | FN | FP | TN | recall | precision | false alarms on correct patches |
|---|---|---|---|---|---|---|---|
| explicit_only | 3 | 2 | 6 | 13 | 3/5 | 3/9 | 6/19 |
| **default (frozen)** | 3 | 2 | **9** | 10 | 3/5 | 3/12 | **9/19** |
| strict | 4 | 1 | 10 | 9 | 4/5 | 4/14 | 10/19 |

**The guard catches 3 of the 5 failures, but it also refuses about half of the correct patches.** dev24 (4 replays, no false alarm) did not predict this.

**The 9 false alarms under `default`, by cause** (each checked by reading the probe output):

| task | flagged | cause | class |
|---|---|---|---|
| anko-default | R3 chained defaults | **The probe's expected value is wrong.** For `f(5, 1)`, `d` = 4, not 8. The patch is right. | probe bug |
| anko-typed | R10 nil to primitive | A precondition (`var n: int = 5`) fails in the patch. The probe reports that as a violation of R10 instead of exit 2. The patch may have a real gap that the hidden tests don't check. | precondition reported as violation |
| bandit-interprocedural | R2 taint propagation | Expects a reassignment to a clean value to kill taint (flow-sensitivity), which the task does not state. | over-reading |
| superjson | R5 classFilter | Assumes message sanitization redacts URLs; the task does not define the sanitization rule. | over-reading of a guessed rule |
| prometheus | R4 exact precision | A defensible reading of explicit text, which the hidden tests don't check. Acting on it cost the task in the guarded arm. | spec stricter than hidden tests |
| yjs | R4/R8/R11 delete-set in merged update | The pass side was never checked (the writer said so). It may be a real but untested gap, or the probe's scenario may be wrong. | unverified probe |
| happy-dom-abort | regression (1 test) | The test name contains today's date, so its ID changes daily. | regression-ID instability |
| wazero | regression (1 test) | The test name contains a pointer address (`TestEncodeDecodeExternRef/c0001db880`). | regression-ID instability |
| happy-dom-deterministic | regression (5 tests) | 4 existing tests only check that `observe/unobserve/disconnect` don't throw and that `takeRecords()` returns `[]`. A correct implementation keeps them passing (the v2 writer's mock does), so the patch really broke them; the hidden tests just don't cover it. Plus 1 flaky timer test. *Corrected 12-09 17:15; first classified as "intended change".* | real regression the hidden tests don't check (+1 flake) |

**The 2 misses:** go-critic and koota-pair, both under `default`. `strict` catches koota-pair through an ambiguous advisory (R7).

### 6.3 What this says about which guards to write

1. **Specific refusals are cheap even when wrong.** Per-task outcomes:
   - Among the baseline-solved tasks, the guard's refusals cost 2 of 9 (22%); the generic control refusal cost 7 of 19 (37%).
   - The 2-of-12 flip rate on untouched tasks puts noise at about 17%.
   - The agent checks a specific claim, and usually either fixes a real gap or leaves code that passes the hidden tests.

   This is why a guard with 25% precision still matched the baseline. **A specific refusal is not free, though:** prometheus was lost because the agent chased a stricter-than-tested reading.
2. **About half the false alarms are cheap, mechanical fixes. None of these were applied to the ho24 numbers above** (doing so would be tuning on the held-out set).
   - **Regression-ID normalization:** strip dates, hex addresses and similar from test IDs, or require a lost test to be absent under a fuzzy match. This removes 2 of 9.
   - **A positive-control check in every probe:** if the probe's own precondition fails, exit 2, not 1. This removes anko-typed.
   - **Validating each probe against a reference implementation,** or at least a hand-written mock, before freezing. Writers did this for 2 of 24 tasks; it would catch anko-default's wrong expected value. **The validation step only checks that probes fail on base, which says nothing about false alarms.** This is the biggest process gap.
3. **Regressions in tests that encode the old behavior should not block,** via `regression.expected_changes`. *Correction (17:15): happy-dom-deterministic turned out not to be such a case.* Its lost tests are no-throw checks that a correct implementation keeps passing. So on ho24 the regression false alarms are 2 ID-instability cases, 1 real regression the hidden tests don't check, and 1 flake.
4. **Probes should check only what the text pins down.** bandit (flow-sensitivity) and superjson (redaction rule) fail on details the task leaves open. Writers rated these explicit because the sentence is explicit, but the probe fixes a detail the sentence does not. A probe should test only the literal rule, or be marked ambiguous.
5. **`strict` is not worth it.** It gains one catch (koota-pair) for one more false alarm. The same ordering held here as in the theorem `default_le_strict`; it just doesn't pay.

**For a next held-out run (a new task set):** use `explicit_only` for probes plus normalized regressions (advisory only when inside the files the task changes), and require a mock-implementation pass for every probe. Projected on ho24 (post hoc, so optimistic): false alarms 9 → about 4 (3 regressions + anko-typed + anko-default), keeping all 3 catches; bandit, superjson, prometheus and yjs would remain unless writers stop over-reading. It must be tested on fresh tasks before it can be claimed.

## 7. Guard v2: design from the build set (ho24 is build data from 2026-12-09 16:00)

### 7.1 More labeled patches: the v1 ho24 specs on the reference solutions and the control arm (all 24 tasks)

| patch set | hidden pass/fail | `default`, gate v1 | `default`, gate v2 (normalized IDs) |
|---|---|---|---|
| baseline (`ho24_dsflash_r1`) | 19/5 | TP 3, FP 9 | TP 3, FP 7 |
| **reference solutions** (oracle) | 24/0 | **FP 19/24** | FP 18/24 |
| control-arm final patches | 13/11 | TP 4, FN 7, FP 7 | TP 4, FN 7, FP 6 |

**The v1 guard refuses 79% of the reference solutions.**
- Part of that is replay artifacts. Example: anko-typed's reference patch only edits the grammar, and the grader regenerates the parser.
- More of it is real: **the references themselves do not do everything their task text states.** Examples:
  - optique's text requires the literal substring "requires option" in the error message;
  - bandit's text requires taint through "nested functions".

  The hidden tests don't check these. **So agreement with the hidden tests is a noisy ground truth for a text-derived guard, and a guard that follows the text faithfully cannot reach full precision against it.**

### 7.2 v2 pilot: v2 specs (written blind, prompt v4/v4.1) vs v1 specs, on 8 ho24 tasks and all 4 patch sets

Pilot tasks: anko-default, anko-typed, bandit-interprocedural, superjson, happy-dom-deterministic, yjs, arktype, optique (`tmp/guard_eval/v2_compare.txt`).

| patch set (8 tasks) | v1 `default` | v2 `default` |
|---|---|---|
| baseline | TP 2, FP 6, TN 0 | TP 2, **FP 2**, TN 4 |
| reference solutions | FP 8/8 | **FP 4/8** |
| control | TP 3, FN 2, FP 3 | TP 1, FN 4, FP 1 |
| guarded-arm finals | FN 1, FP 2 | FN 1, FP 2 |
| **total** | **TP 5/8 failures, FP 19/24 passes** | **TP 3/8, FP 9/24** |

- **v2 halves the false alarms.** Of v2's 4 refusals of reference solutions:
  - 1 is a replay artifact;
  - 1 is an over-reading (arktype R9 stretched a pinned message to an unmentioned case);
  - 2 are text requirements that the reference itself breaks.
- **v2 also loses recall on the control patches.** The 3 control failures that v1 caught and v2 missed:
  - anko-typed: the v1 "catch" was the unpinned `var n: int = 5` probe (the same probe bug as v1's false alarm), not the semantics the hidden tests check;
  - superjson: the v1 R5 classFilter check fired, but the hidden failure is the order of the processing steps;
  - optique: v1 R10/R11 fired, but the hidden failure is completion filtering. v2's R5 saw a garbled feature error ("requires option `the required option`") and reported "no info" instead of a violation.

  So most of v1's extra recall was coincidence, but the optique case shows the exit-2 rule can hide real failures.
- **The mock check works:**
  - it caught a wrong expected value of the anko-default type and an unpinned precondition (anko-typed R6/R7);
  - it caught several broken probes (syntax errors, a broken overlay dir);
  - the yjs writer made crashes map to "no info" instead of "violated".
- **The 2 misses on ho24 v1** (go-critic, koota-pair) were combinations of forms the text lists that no probe exercised:
  - go-critic: a dot import combined with a missing member;
  - koota-pair: pair-level combined with trait-level tracking.

### 7.3 Prompt v4.2, frozen for ho24b (`SPEC_WRITER_PROMPT_v4.2_frozen_ho24b.md`, 2026-12-09 19:10)

v4.1 plus three rules:
1. **Exit 1 when the new feature itself misbehaves while the scenario is built,** if the misbehavior is something the text pins (e.g. a wrong error message). Exit 2 only for unpinned inputs, the environment, or a missing entry point.
2. **"Pinned" means stated, not inferred.** A message or rule given for one situation is not pinned for a neighbouring one.
3. **Table-driven probes** that cover every form, mode or kind the text lists for a rule.

The gate (v2), the Lean decision procedure and the `default` policy are unchanged. The refusal message is unchanged, to keep the comparison with the ho24 guarded run clean.

## 8. Held-out results for guard v2 (ho24b), written 2026-12-10 17:00, after all 24 ho24b specs were frozen

**Setup:**
- ho24b is 24 fresh tasks, none of which were used to design anything.
- Specs are v2, prompt v4.2 frozen 12-09 19:10; Sonnet writers saw only the task text and the starting repo; every spec had VALIDATION PASS and MOCK PASS and was frozen before its guarded batch.
- Gate v2, the Lean `GuardPolicy` (`default`) and the refusal message are unchanged from ho24; DeepSeek V4.1 Flash, max effort, one trial per task, at most 1 refusal.
- Costs: baseline $2.98, guarded $3.55 (4 batches).

### 8.1 End to end

| arm | solved |
|---|---|
| baseline `ho24b_dsflash_r1` | 14/24 |
| guarded `ho24b_dsflash_guard_b1..b4` | 15/24 |

As on ho24, two separate runs differ by about ±2 tasks from noise alone, so this comparison says little. §8.2 is the measurement to use.

### 8.2 Paired before/after: the same trajectory graded at the refusal and at the end

**Method** (`guards/tools/replay_traj.py`, `regrade_pre.py`):
- Replay the trial's recorded commands in a fresh container of the task image.
- Take the graded diff at the refusal and grade it with the benchmark's own grader.
- A replay counts only if it reproduces the graded final patch. All 8 ho24b replays did; 35 of 36 ho24 replays did, and arcane-drift (control) diverged and is left out.
- **Grader check:** re-grading the 4 ho24 flips (both the patch at the refusal and the final one) gave the same rewards.

**Reward at the refusal → final reward, per refused trial:**

| arm (specs) | refusals | failing at refusal → **rescued** | correct at refusal → **broken** | net |
|---|---|---|---|---|
| guard v1 (ho24) | 12 | 4 → 3 (arktype, anko-default, vulture) | 8 → 1 (prometheus-typed-label-sorting) | +2 |
| **guard v2 (ho24b)** | 8 | 5 → 2 (oxvg, pebble) | 3 → 1 (csstree) | +1 |
| guard, both sets | 20 | 9 → 5 | 11 → 2 | +3 of 48 tasks |
| control (ho24, generic message) | 23 | 12 → 1 (wazero) | 11 → 0 | +1 |

**Findings:**
- **Rescues:** a refusal that names the violated requirement repairs a failing patch far more often than a generic "re-check everything": 5/9 vs 1/12 (Fisher exact two-sided p = 0.046).
- **Harm:** the targeted refusal is not free. It broke 2 of 11 correct patches; the generic one broke 0 of 11.
- **Same-run counterfactual (both sets):** 32/48 without the refusals, 35/48 with them.
- **Counts are small.** The guard's net gain is 3 tasks out of 48, and 2 of the 3 v2 outcome changes go each way.

### 8.3 v2 vs v1 as a classifier

| | v1 on ho24 | v2 on ho24b |
|---|---|---|
| refusals that hit a failing patch (precision) | 4/12 | **5/8** |
| failing first submissions refused (coverage) | 4/6 | 5/10 |
| baseline patches replayed: TP / FN / FP / TN | 3 / 2 / 9 / 10 | 3 / 7 / **2** / 12 |
| false-alarm rate on correct agent patches | 9/19 = 47% | **2/14 = 14%** |
| reference solutions flagged | 19/24 | 20/24 |

**v2 did what it was designed for: false alarms on correct agent patches fell from 47% to 14%.** It paid for this with recall: it caught 3 of the 10 failing baseline patches, and 7 failures passed every probe. The 7 missed tasks (httpx-multipart, httpx-streaming, langchain, obsidian, participle, pebble, termenv) need a per-task look at what the hidden tests check that the probes did not.

### 8.4 Why the reference solutions are still flagged (20/24) while correct agent patches mostly pass (2/14 flagged)

All 52 probe fires on the reference patches, by cause. The classification is my reading of each probe output against the task text; the shares are rough. Every fire, with its pins and output, is in `tmp/guard_eval/ho24b_oracle_probe_fires.txt`.

| cause | examples | share |
|---|---|---|
| **The reference deviates from the task text, and the hidden tests do not check that point.** The probe is faithful to the text. | bandit R10 (crashes on a corrupted cache; text: "discard corrupted entries"); mashumaro R6 (Annotated alias collision not detected; text: "all alias types"); participle R0/R3 (`@Ident \| @Ident` reported as unreachable; the text gives it as the first/first example); oxvg R3/R4 (keeps groups no selector involves; text: "unrelated parts remain optimizable"); goreleaser R6/R9 (extra_files attempts not recorded; text: "including extra_files", "record every attempt"); csstree R6 (font-family list cut to the first name) | ~40% |
| **The probe over-reads**: it pins a detail the text does not state, often contradicting the writer's own ambiguity notes | csstree R5 (`background-size` initial "auto" vs "auto auto"); bandit R6/R8 (cache-stat counting, output of maintenance flags); vitest R2 (type validation inferred from a type column); termenv R2/R3 (non-SGR CSI treated like SGR); langchain R11 (sharing across methods); effect R6 (refinement members) | ~30% |
| **Interface or usage assumption**: the probe drives an unpinned API differently from the reference | kea R4–R9 (how leaves are exposed: values come out stale, so the probe's usage pattern is not the reference's); kombu R4/R11 (per-channel vs global tags); csstree R3 (expects a `border-width` key) | ~20% |
| **Regression check vs tests the task's own test patch rewrites** | prometheus TestFeaturesAPI/TestOpenAPICoverage (golden files), pebble TestEventListener, goreleaser TestRunPipe_DirUpload | 4 tasks |

So the reference rate (20/24) mixes three things:
- **probes stricter than the benchmark but faithful to the text**, which only matters if an agent copies the reference's choices;
- **real over-reading**, which costs agents;
- **usage mismatch**, which costs agents that use the API like the reference does.

For gating agent patches the relevant number is 2/14, because the agents and the spec writers (both LLMs) tend to read the text the same way.

**The harm cases follow the over-reading:**
- csstree, v2: refused a correct patch for R5's "auto" (an over-read initial-value spelling).
- prometheus-typed-label-sorting, v1: same pattern.
- In both, the agent complied and then failed the hidden tests.

### 8.5 Gate bug found in the ho24b run (fixed as gate v2.1; ho24b ran with v2)

**Bug:** the csstree refusal also listed two phantom "regressions", which were fragments of one test name.
- The name `decode/encode ident encode (46) "\x7f…\x9f"` contains U+0085, a Unicode line break.
- `validate_spec.py` writes and reads test lists with `splitlines()`, which splits at U+0085; the in-container gate used `split("\n")`, which does not.

**Impact on this run:** the refusal would have happened anyway (R5 is explicit and blocks), but the message showed the agent two non-existent regressions.

**Fix:**
- `mswea_guard.py` now uses `splitlines()` on both sides (`GATE_VERSION` v2.1).
- `test_guard_unit.py` case 6 covers it.
- Unit case 5, a stale check from before guard mode existed, was replaced by a fail-open check. All 7 cases pass.

### 8.6 What to change next (design from ho24 + ho24b, which are now both build data)

1. **Refuse only on R0 (smoke) and "failing for a pinned, quoted reason"; downgrade inferred pins to advisory.** The harms and most of the over-reading come from `pinned` entries whose `by` is an inference ("CSS initial values", "type column", "existing behavior"), not a quote.
   - Make the writer mark each pin `quoted` or `inferred`.
   - Have the Lean policy block only on probes whose failing case uses quoted pins.
   - This can be evaluated offline on the 20 refused trials plus all replays, at no API cost.
2. **Validate probes against a second, independent mock with different but valid unpinned choices** (another API usage, another spelling of unpinned values). The kea, kombu and csstree usage mismatches would have shown up as mock failures.
3. **Regression check:** allow `expected_changes` for golden or snapshot tests when the text adds a feature that such tests enumerate (feature lists, OpenAPI coverage, event-listener output), or re-run those tests with the agent's own test changes.
4. **Recall:** look at the 7 missed failures (offline, against the hidden-test failure messages, since ho24b is now build data) to see whether the misses are untested forms (table coverage) or behaviors the text states but no probe checks.
5. **Evaluation protocol:** keep the paired before/after measurement as the primary metric. It needs no extra model calls and removes most of the run-to-run noise.

## 9. Replicates (2026-12-11): second guarded run and the ho24b control

- End to end on ho24b: baseline 14, guarded 15 and 18, control 19. Single-run noise spans 5 tasks.
- Paired, guard run 2: rescued 2 of 4 (bandit R8+R9, kombu R2), broke 0 of 3; prometheus-transactional (1 regression) diverged on replay.
- Paired, ho24b control: rescued 0 of 3, broke 0 of 18; the patch was left unchanged in 10 of 21.
- Combined: guard 7/13 rescued, 2/14 broken; control 1/15 rescued, 0/29 broken. Rescue p = 0.011.
- csstree was refused again on the over-read R5 (patch already failing, so no effect); the "stated details" rule of `tmp/guard_eval/quoted_pin/RESULT.md` would drop it.
- Tool fix: `replay_traj.py` now accepts short base hashes (langchain's task.toml); the control replays were completed after the fix.
