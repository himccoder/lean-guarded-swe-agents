# Guard specs for DeepSWE tasks

Part of the guarding experiment (see `experiments/DeepSWE/EXPERIMENT_LOG.md` §13).

**Writer.** For every task, a stronger model (Claude Code, one subagent per task) writes a *spec* before any guarded run.

**Contents of a spec:**
- the task's requirements, each classified;
- an executable *probe* per requirement where one is feasible;
- a regression script for the repo's existing tests.

**How it is used.** The spec is the raw material for the guard. The guard runs the probes against the agent's work when the agent tries to submit. The Lean predicates that decide what to do with the probe results come later; they are not part of the spec.

**Sets.** `dev24` is the build set and `ho24` is the held-out test set. Both are specified with exactly the same procedure and instructions.

## What a spec writer may and may not use

**Allowed:**
- `data/deep-swe/tasks/<task>/instruction.md` (the task text the agent sees);
- `task.toml`;
- the starting repository, via `tools/extract_repo.sh` and `tools/run_in_task.py`.

**Forbidden:** anything that reveals the hidden tests or the reference solution, or how agents did:
- the task's `tests/` and `solution/` directories, and `environment/` apart from the Dockerfile;
- anything under `tmp/runs/` (agent trajectories and results);
- `experiments/DeepSWE/results/`, `EXPERIMENT_LOG.md`, and other tasks' specs;
- the internet. The upstream projects are public and may contain the real implementation.

## Layout: `specs/<task>/`

```
spec.json                  the spec (schema below)
probes/setup.sh            optional: one-time setup (e.g. build a binary into $GUARD_SHARED)
probes/R1.sh ...           one probe per probed requirement
regression.sh              runs the repo's existing tests; writes the IDs of passing tests to $1
base_results.json          written by tools/validate_spec.py (probe results on the unmodified repo)
regression_base_passed.txt written by tools/validate_spec.py
```

## spec.json

```json
{
  "task": "<task dir name>",
  "language": "go|python|typescript|javascript|rust",
  "summary": "2-4 sentences: what the change is and the public interface it adds or changes",
  "setup": "probes/setup.sh",
  "requirements": [
    {
      "id": "R1",
      "kind": "explicit | implied | ambiguous",
      "category": "new_behavior | preserve_behavior | interface | error_handling | output_format | process",
      "source_lines": [12, 13],
      "quote": "verbatim span of instruction.md the requirement comes from",
      "statement": "precise, testable restatement: inputs, the observable result, and how it is checked",
      "interpretations": [
        {"id": "a", "text": "...", "recommended": true, "rationale": "why this reading (cite the text/codebase)"},
        {"id": "b", "text": "..."}
      ],
      "probe": "probes/R1.sh",
      "base_expected": "fail | pass",
      "no_probe_reason": "only when probe is null"
    }
  ],
  "regression": {
    "script": "regression.sh",
    "scope": "which existing tests it runs and why",
    "timeout_sec": 900
  },
  "notes": "doubts, probe limitations, anything a reviewer should know"
}
```

### Fields

**`kind`**
- `explicit`: the text states the requirement.
- `implied`: it follows necessarily from the text, from existing conventions in the codebase, or from the stated interface, but is not stated. Put the reasoning in `statement`.
- `ambiguous`: the text admits several reasonable readings that lead to different observable behavior. Give at least 2 `interpretations` with exactly one `recommended`. The probe, if any, checks the recommended reading.

**`category`**
- Use `process` for instructions about how to work, e.g. "inspect X before implementing" or "commit on a new branch". These usually get `probe: null`, except for checkable ones such as "commit everything".

**`source_lines`**
- 1-based line numbers of instruction.md.
- `quote` must be copied verbatim (whitespace may differ).
- An `implied` requirement quotes the text it is implied by, or has an empty quote.

**`base_expected`**
- What the probe reports on the *unmodified* repository:
  - `fail` for new behavior that does not exist yet;
  - `pass` for existing behavior the change must preserve.

**Coverage**
- Every sentence of instruction.md that constrains observable behavior must be covered by some requirement.
- Split compound sentences into atomic requirements: one checkable property each.

## Probe contract

Each probe is a bash script run as `bash /guard/probes/R1.sh` with cwd `/app` (the repo root). It runs in the task's own image: same toolchain, no network, 2 CPUs and 3 GB of memory, under amd64 emulation (slow: aim for < 60 s, hard limit 300 s).

**Exit codes**
- `0`: the requirement holds.
- `1`: the requirement is violated. Print 1–5 lines to stdout saying what was run, what was expected and what was observed, concretely enough that a developer could act on it, e.g. `expected exit 0 and identical bytes; bounded csv-stream output differs from unbounded at byte 1532`.
- `2`: could not evaluate, because of the probe's own problem, e.g. setup failed. The guard treats `2` as "no information", never as a violation.

A *missing* interface is a violation (`1`), not an evaluation failure. This covers an unknown CLI flag, an undefined function, or a missing module export. Distinguish the two deliberately. For example, compile errors that name the interface the task specifies count as `1`; errors anywhere else count as `2`.

**Environment**
- `$GUARD_TMP` is a fresh writable directory for this probe.
- `$GUARD_SHARED` holds whatever `probes/setup.sh` produced.
- `PYTHONDONTWRITEBYTECODE=1` and `CI=1` are set.

**Leave the repository as you found it**
- Never modify or delete tracked files.
- Put build outputs and fixtures in `$GUARD_TMP` / `$GUARD_SHARED`.
- If a probe must place a file inside the repo (e.g. a Go `_test.go` in a package directory, or a test file a framework only discovers in-tree), name it `zz_guard_<id>_*` and remove it with `trap ... EXIT`.
- `tools/validate_spec.py` fails the spec if `git status` changes.

**Test only through public interfaces**
- Use what the instructions name (CLI flags, function or type names, file formats, messages), plus pre-existing public API of the repo.
- Never test private helper names you invented. The agent will implement the behavior its own way.
- Check exactly what the text states, no more. Where the text is loose (e.g. "includes integer fields `spills=<N>`"), the probe must be equally loose. Over-strict probes push correct solutions toward wrong behavior, and that costs more than a missed check.

**Further rules**
- **Deterministic:** no timing-dependent assertions unless the requirement is about timing, and then with generous margins.
- **Self-contained:** probes may reuse helper scripts in `probes/` (e.g. `probes/lib.sh`).

## Regression script

`bash /guard/regression.sh <out_file>`, cwd `/app`.
- It runs the repo's **existing** tests that are relevant to the area the task touches. Run the whole suite if it finishes in a few minutes under emulation.
- It writes one stable ID per passing test to `<out_file>`, e.g. `pkg/path::TestName` or `tests/test_x.py::test_y`.
- It exits `0` if the tests ran (even if some failed) and `2` if they could not run.
- Prefer machine-readable output: `go test -json`, `pytest -rA` / junit, the JSON reporters of vitest/jest/mocha, `cargo test` output lines. Several images ship CTRF reporters.
- Keep it within `timeout_sec` (≤ 1200).

## Validation

```
experiments/DeepSWE/guards/tools/extract_repo.sh <task>                    # repo copy for browsing: tmp/guard_repos/<task>
.venv-pier/bin/python -I experiments/DeepSWE/guards/tools/run_in_task.py <task> -- '<bash>'   # try things in the image
.venv-pier/bin/python -I experiments/DeepSWE/guards/tools/validate_spec.py <task> [--only R1,R2] [--no-regression]
```

A spec is done when `validate_spec.py <task>` prints `VALIDATION PASS`:
- the schema is valid;
- every probe gives its `base_expected` result on the unmodified repo;
- the regression script ran and recorded passing tests;
- the repo is unchanged.

For a probe expected to `fail` on base, read its output: it must fail *for the right reason*, i.e. the feature is missing, not a bug in the probe.

## Spec v2 (2026-12-09, after the ho24 held-out run)

The ho24 replay (ANALYSIS.md §6) showed 9 false alarms on 19 correct patches. v2 changes the contract to remove their causes. A v2 spec has `"version": 2` at the top level.

**R0: the smoke requirement.** Every v2 spec has a requirement `R0`:
- kind `explicit`, category `interface`, `base_expected: "fail"`;
- its quote is the sentence that introduces the feature;
- its probe checks that the new entry points exist and that the simplest example in the text runs;
- it exits 1 when the feature is missing, does not compile or import, or crashes on the simplest use.
- **A build failure in setup.sh is R0's to report.** R0 exits 1 with the build error, even if shared helpers make the other probes exit 2 in that case. Otherwise a patch that does not build would be accepted with every probe at "no info".

**Exit codes.**
- `0`: the requirement holds.
- `1`: the probe observed exactly the behavior its requirement forbids.
- `2`: the probe could not build its scenario (missing entry point, compile error, unrelated exception, failed precondition). Print what was missing.

On the starting repo most v2 probes therefore exit 2, and `validate_spec.py` accepts 1 or 2 for `base_expected: "fail"` in a v2 spec. The positive check is the mock.

**`pinned` (required for every probed explicit or implied requirement).** List each concrete detail the probe asserts and what pins it down:

```json
"pinned": [
  {"detail": "f(5, 1) returns 4 (c = b*2 = 2, d = c*2 = 4)", "by": "line 12: defaults are evaluated left to right"},
  {"detail": "error type is TypeError", "by": "all readings agree: line 20 says 'raises TypeError'"}
]
```

A detail that is neither quoted nor the same under every reasonable reading belongs in an `ambiguous` requirement (advisory only).

**`regression.expected_changes`** (optional): a list of fnmatch globs or substrings naming existing tests whose asserted behavior the task text explicitly changes. A lost test that matches one of them does not block.

**Mock (positive control).** `mock_results.json` in the spec dir is written by:

```
validate_spec.py <task> --patch tmp/guard_out/<task>/mock.patch --label mock --no-regression
```

Every probe must hold on the writer's mock implementation ("MOCK PASS"). The final mock run also runs the regression. Every existing test lost on the mock is either a mock bug (fix the mock) or an intended change (`regression.expected_changes`, with the sentence cited). This makes the expected-changes check mechanical (v2.1, 12-09 17:10). A v2 spec is ready only with `base_results.json` (all OK) and `mock_results.json` (pass).

**Regression check, gate v2.**
- Test IDs are normalized before comparison: dates, times, addresses, UUIDs, durations and long numbers are replaced by placeholders (`tools/testids.py`).
- Base runs are repeated 3 times, and only tests passing every time are recorded.
- At submission, a lost test must also be lost in a second run (flake filter).
