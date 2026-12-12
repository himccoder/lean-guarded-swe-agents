# SWE-bench Pro V1 vs V2: why our agent scores ~52% on V1 and ~93% on V2

*2026-11-23. Agent: `passed_workflow_1`, DeepSeek-V4.1-Flash. Raw data: `tmp/analysis/`, `tmp/runs/pro_v1_*`, `tmp/runs/pro_v2_full_baseline`.*

## TL;DR

1. **The V1 grader works.**
   - When the same patch is graded by both the V1 and V2 graders, they return the same verdict on **24 of 26 tasks**. The two disagreements are explained below.
   - Regrading the V1 failures gives the same result every time: 14 of 14 fail again.
   - The official reference fix passes on 47 of 48 tasks, and an empty patch passes 0 of 12.
2. **The task text causes the gap, not the grader.**
   - On the 26 tasks graded in both versions, the agent's patches written from **V1 text pass 12/26**. Its patches written from **V2 text pass 24/26, graded by the V1 grader**.
   - The code, repository and model are the same; only the task description differs.
3. **V1 text is underspecified.** Its hidden tests often require private names, exact signatures or exact values that the text never mentions:
   - When the V1 text names every new identifier the tests use, the agent solves **22/31 (71%)**.
   - When it doesn't, the agent solves **3/16 (19%)**.
   - Fisher exact test: p = 0.002.

   V2 rewrote the text to state these details, sometimes word for word from the tests.
4. **Implication.** V1 partly measures whether the agent guesses hidden implementation details. V2 measures whether it implements a detailed spec. Neither reading is a harness bug on our side.

## 1. Setup

| | V1 | V2 |
|---|---|---|
| Tasks | 731 | 642 (89 removed) |
| Images | `jefzda/sweap-images` (full upstream git history; we strip post-base history in the agent sandbox) | `ghcr.io/scaleapi/swe-bench_pro-v2` (sanitised) |
| Grader | official `swe_bench_pro_eval.py` logic (`evaluate_v1.py`) | official `v2/tasks/<id>/tests/test.sh`, patch replay (`evaluate.py`) |
| Agent sandbox | offline (`--network none`) | offline |
| Baseline score | **25/48 = 52%** (95% CI 38–66%) | **179/192 = 93%** |

Batch 1 is 24 tasks sampled from V2. Batch 2 is 24 tasks sampled from all of V1. The two batches give similar scores (12/24 and 13/24).

## 2. Is the V1 grader broken? No.

| Check | Result |
|---|---|
| Official reference fix passes on V1 | 47/48 (fails on element-web-1077, which is broken in the V1 image even when graded alone) |
| Empty patch passes on V1 | 0/12 |
| V1 failures regraded on V1 (repeatability) | 0/14 pass again, so grading is deterministic |
| **Same V1-run patches, V1 grader vs V2 grader** | **same verdict on 24/26** |
| Hidden test patch identical in V1 and V2 | 11 of the 14 tasks that fail on V1 but pass on V2 (67% across all 642 tasks) |
| Test runner (`run_script.sh`) differences | infrastructure only: number of workers, `--forceExit`, which packages are listed |

The two tasks where the graders disagree:
- **element-web-1077**: the V1 environment is broken; the reference fix fails 37 tests.
- **protonmail-6dcf**: V2's grader is *stricter*. It checks 17 required tests where V1 checks 3.

## 3. Cross-grading: separating "the text" from "the tests"

These are the same 26 tasks graded in both of our runs. Each column is "whose patch → which grader".

| | V1-text patch → V1 grader | V1-text patch → V2 grader | V2-text patch → V2 grader | **V2-text patch → V1 grader** |
|---|---|---|---|---|
| Resolved | 12/26 | 12/26 | 26/26 | **24/26** |

- Code written from V1 text fails both graders.
- Code written from V2 text passes both graders.

So the outcome depends on which text the agent read, not on which grader scores it.

The two V2-text patches that fail the V1 grader:
- **element-web-1077**: broken in the V1 environment.
- **flipt-abaa**: V2 revised both the reference fix and the tests for this task.

## 4. Case analysis: the 13 V1 failures where the reference fix passes, on tasks also in V2

| Task | Why it fails on V1 | Named in V1 text? | Stated in V2 text? | Category |
|---|---|---|---|---|
| teleport-3fa6 | Test builds `Forwarder{cfg: ...}`, so a compile error fails all 43 tests | no (`cfg` 0×) | yes: "must hold its configuration in a private field named `cfg`" | **Unstated requirement** |
| vuls-3f8d | Test calls private method `findPortTestSuccessOn` | no (0×) | yes, with full signature | **Unstated requirement** |
| navidrome-6b3b | Test uses type `walkResults`; build fails | no (0×) | yes: "`walkDirTree` must accept `(ctx, rootFolder string, results walkResults)`" | **Unstated requirement** |
| flipt-cd18 | Test expects `*Git` / `*Local` pointer fields; build fails | no | yes: "must become nil-able pointer fields, typed `*Local` and `*Git`" | **Unstated requirement** |
| qutebrowser-3e21 | Test calls `KeyInfo(key)`, but the agent's version needs `modifiers`; 1,869 tests fail to collect | vague ("changing default values") | yes: "`modifiers` must be optional and default to `NoModifier`" | **Unstated requirement** |
| qutebrowser-394b | Test asserts exact struct format strings (`'<4sBBBBB7x'` etc.) | no | yes, all format strings listed | **Unstated requirement** |
| openlibrary-7edd | Test asserts `fq == ['-type:edition']` (a list) | no | yes: "pass … `fq=['-type:edition']`" | **Unstated requirement** |
| ansible-3889 | Test asserts exact `run_command.call_count` (2 ≠ 3) | no | yes: "must run a `-L` chain listing … before any rule change" | **Unstated requirement** (mock call count) |
| element-web-1216 | Snapshot test: exact DOM, `<i class="mx_ExternalLink_icon">` | no | yes: "empty `<i>` whose only attribute is `class`…" | **Unstated requirement** (exact markup) |
| openlibrary-d40 | Test calls `check_cover_url_host(url)` with one argument; the agent followed the spec, which requires two | **text contradicts test**: V1 specifies `check_cover_url_host(cover_url, allowed_cover_hosts)` | yes: "optional collection of allowed hosts, callable with only the URL" | **Spec contradicts test** |
| qutebrowser-9ed7 | Agent's patch broke an existing test (unbalanced-parentheses colour validation) | **yes**, mentioned | yes | Agent mistake |
| vuls-878c | Agent left CVSS v2/v3 fields empty for some sources | partly ("must contain … CVSS metrics") | yes, much more detail | Agent mistake (vague spec) |
| NodeBB-a5af | Agent removed an existing translation key; an existing test fails | no | yes: "do not remove … `restrict-chat`" | Agent mistake (V2 adds an explicit guard) |

**Tally:**
- **9 unstated requirements.**
- **1 contradiction.**
- **3 agent mistakes.** All three pass when the agent reads V2 text.
- Separately, 1 V1 environment is broken (element-web-1077).

The same pattern shows up in batch-2 failures that have no V2 counterpart: vuls-e6c0 needs `parseApkInstalledList` (0× in V1 text), and teleport-ba6c needs `componentStateEnum` (0×).

## 5. Statistical check across all 47 V1 tasks where the reference fix passes

**Metric.** For each task, I listed the code-like identifiers (camelCase, snake_case or containing digits, comments excluded) that the reference fix *introduces* and the hidden tests *use*. I then checked whether the task text mentions all of them.

| V1 text mentions all of them? | Tasks | Solved |
|---|---|---|
| yes | 31 | 22 (71%) |
| no | 16 | 3 (19%) |

Fisher exact test: p = 0.002. A looser identifier filter gives 79% vs 26% (p = 0.0004).

Across the dataset:
- **29%** of V1 tasks have at least one test-required identifier missing from the text. V2 lowers this to **23%**.
- V2 also adds exact values, signatures and behaviours that a name count can't capture; see the table in section 4.
- The 89 tasks V2 removed were worse than the ones it kept: **37%** of them were missing identifiers.
- V2 text is **1.7× longer** at the median.

## 6. Caveats

- **Sample size:** 48 V1 tasks and 26 cross-graded tasks. The cross-grading result (12 vs 24 out of 26) is large relative to that sample. The overall V1 score still has a ±14-point CI.
- **Identifier metric:** the identifier metric is a heuristic. It misses requirements on values or behaviour, and it can count incidental names.
- **Agent stochasticity is small:** a repeat V1 run on batch 1 scored 11/24 against 12/24, agreeing on 23 of 24 tasks. The one flip was protonmail-6dcf, the same task where the graders disagree. Randomness is about ±1 task per 24, far below the V1/V2 gap.
- **What V2 really measures:** V2's text now nearly describes the hidden tests. Its scores of 87–99% therefore reflect following a detailed spec more than solving a realistically specified issue.

## 7. Recommendation

- **Neither version is cleanly "correct" for our purpose.**
  - V1: about a fifth of tasks fail for reasons no agent could infer from the text, so step-guards can't help on those either.
  - V2: near the ceiling, so it leaves little room to show an improvement.
- **Options:**
  - **(a) Use V1, but report and analyse the "fully specified" subset separately.** That is the tasks whose text names everything the tests need; the baseline scores 67% there (see section 8), but few of its failures are guard-addressable.
  - **(b) Use DeepSWE 1.1, as Ricky suggested.** Check its specification quality with the same identifier test before committing.
  - **(c) Use V2's hard subset,** if it isn't saturated.
- **For the guard experiments, either way:** score on tasks where failure is the agent's fault (category "Agent mistake"), since that is what a guard can fix.

## 8. Follow-up: baseline on the "fully specified" V1 subset (2026-11-25)

I tested option (a) directly. From the V1 tasks whose text names every test-required identifier (and which V2 kept), I sampled a fresh batch of 24 the agent had never seen.

| | Solved |
|---|---|
| New batch (gradable tasks only) | 13/22 (59%) |
| Earlier tasks from the same pool | 22/30 (73%) |
| **Fully specified subset, combined** | **35/52 (67%)** |
| All V1 tasks, for comparison | 25/47 (53%) |

Notes on the new batch:
- 2 element-web tasks were excluded: their test runs exceed the laptop's memory, even for the reference fix graded alone.
- For 2 vuls tasks, the reference fix downloads Go packages during the tests. These pass once the grader has network access (`evaluate_v1.py --network bridge`).

**Why the 9 gradable failures fail:**

| Category | Count | Examples |
|---|---|---|
| Exact value or format not stated | 6 | SQL keyword case (navidrome); spaces vs `+` in a search URL (qutebrowser); whitespace in query output (openlibrary-4314); `[]` vs `None` (openlibrary-a48f); test IDs never named (protonmail-c6f6); table truncation format (teleport) |
| Text contradicts the test | 1 | openlibrary-0309: the text says to collect keys from "any nested dict", but the test expects top-level keys only |
| Agent mistake | 2 | protonmail-dfe5: did not create the file path the text names; element-772d: broke existing tests |

**Takeaway.** Filtering on identifiers raises the baseline from 53% to 67%. Most remaining failures still come from unstated exact values that the name check can't detect. Only 2 of 22 tasks (9%) failed through agent mistakes, which is the kind of failure a step guard could fix. That is probably too few to measure a guard effect on a subset of this size.
