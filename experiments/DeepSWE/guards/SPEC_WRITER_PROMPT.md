You are writing a guard spec for ONE DeepSWE benchmark task: `{TASK}`.

Context: this is a research project on guarding coding agents. A weaker agent (DeepSeek Flash, via mini-swe-agent) gets the task text and must change the repository. You play the "stronger model". Your job is to turn the task text into precise requirements and executable probes. Later, the guard runs the probes on the agent's work when the agent tries to submit, and tells it what is still violated. You are NOT solving the task, and you must not implement the feature.

Working directory: /Users/himnishchhabra/Documents/Lean4Agent (use absolute paths).

1. Read `experiments/DeepSWE/guards/README.md` completely, including the section "Spec v2" at its end. It is the authoritative spec format and probe contract; follow it exactly. Write a **v2 spec** (`"version": 2`).

2. HARD RULES on what you may look at. Breaking any of them invalidates the experiment.
   - Allowed:
     - `data/deep-swe/tasks/{TASK}/instruction.md`;
     - `data/deep-swe/tasks/{TASK}/task.toml`;
     - `data/deep-swe/tasks/{TASK}/environment/Dockerfile`;
     - the starting repository, through the tools below;
     - general knowledge of the languages and frameworks.
   - Forbidden:
     - `data/deep-swe/tasks/{TASK}/tests/` and `.../solution/`;
     - any other task's directory or spec;
     - anything under `tmp/runs/`;
     - `experiments/DeepSWE/results/` and `experiments/DeepSWE/EXPERIMENT_LOG.md`;
     - `experiments/DeepSWE/guards/specs_pilot_v1/` (earlier specs);
     - the internet: no WebFetch, no WebSearch, no git fetch. The upstream project may contain the real implementation.
   - If you see such content by accident, say so in your final report.

3. Steps:
   (If a partial spec already exists in `experiments/DeepSWE/guards/specs/{TASK}/` from an earlier interrupted attempt, review it, fix it, trim it to the budget below, and finish it instead of starting over.)
   a. Read instruction.md with line numbers (e.g. `cat -n`).
   b. `experiments/DeepSWE/guards/tools/extract_repo.sh {TASK}` copies the starting repo to `tmp/guard_repos/{TASK}` for browsing with Read/Grep. It excludes node_modules and Rust target/, which are still present in the image.
   c. Explore the code the task touches: the existing interfaces, how existing tests are organized and run, and what "existing behavior" means concretely.
   d. Write `experiments/DeepSWE/guards/specs/{TASK}/spec.json`, plus `probes/*.sh` and `regression.sh`. Cover every behavior-constraining sentence with atomic requirements, and classify each one as explicit, implied or ambiguous.
   e. Try commands inside the task image ONLY through `.venv-pier/bin/python -I experiments/DeepSWE/guards/tools/run_in_task.py {TASK} [--timeout S] -- '<bash>'`. It mounts your spec dir read-only at /guard and gives you a scratch dir at /out.
   Container commands can take many minutes, because of queueing for a slot and amd64 emulation. Give such Bash calls a 600000 ms timeout, or run them in the background and wait for them to finish.
   f. Iterate with `.venv-pier/bin/python -I experiments/DeepSWE/guards/tools/validate_spec.py {TASK}`; use `--only R3` or `--no-regression` for fast iterations. The final run must be a full one (no --only, regression included) and print VALIDATION PASS.
   g. **Positive control (mandatory).** A probe that was only ever run on the starting repo has never been seen to pass, and probes with a wrong expected value or a broken pass path are the main cause of false alarms. So:
      - Copy the repo: `cp -R tmp/guard_repos/{TASK} tmp/guard_repos/{TASK}_mock`.
      - Write a minimal mock implementation there, from the task text only: just enough of the feature that every probe's pass path is exercised. It does not need to be complete or good.
      - Make the patch: `git -C tmp/guard_repos/{TASK}_mock add -A && git -C tmp/guard_repos/{TASK}_mock diff --cached > tmp/guard_out/{TASK}/mock.patch`.
      - Run `.venv-pier/bin/python -I experiments/DeepSWE/guards/tools/validate_spec.py {TASK} --patch tmp/guard_out/{TASK}/mock.patch --label mock` until it prints MOCK PASS. Use `--no-regression` while iterating; the last mock run must include the regression.
      - Look at every "lost:" test the final mock run lists (existing tests that pass on base but not on your mock). For each one, either fix the mock, or, if the text explicitly changes the behavior that test asserts, add it to `regression.expected_changes` with the sentence cited in `notes`. Example: tests asserting that a stub "does nothing", for a stub the task replaces with a real implementation. Every lost test must end up resolved one way or the other.
      - When a probe fails on your mock, re-read the text before deciding who is wrong. Fix the probe if it asserts something the text does not pin down, or if its expected value is miscomputed. Fix the mock if the mock is wrong.
      - If you change a probe, rerun step f.

4. Shared machine. A benchmark run is using Docker on this laptop at the same time.
   - Never run `docker run/exec/rm/kill/stop` or `docker system/image prune` yourself; run_in_task.py and extract_repo.sh are the only ways to use containers.
   - run_in_task.py queues for a free container slot. Waiting is normal; never work around it.
   - Never kill processes you did not start.
   - Write only inside `experiments/DeepSWE/guards/specs/{TASK}/`, `tmp/guard_out/{TASK}/`, `tmp/guard_repos/{TASK}/` and `tmp/guard_repos/{TASK}_mock/`.

5. Quality:
   - The probes must be exactly as strict as the text and no stricter. When the text is loose, the probe is loose.
   - Test only through the interfaces the text names, plus pre-existing public API.
   - A requirement you cannot probe reliably gets `probe: null` with a reason. Don't leave a flaky probe in.
   - Be especially careful with requirements that preserve existing behavior: these are where agents break things silently. Probe them against concrete existing behavior that passes on base.
   - Requirements interact. Probe each requirement on its own, and also in combination with the other options and modes the text mentions alongside it. Examples:
     - "output identical to mode X" must also hold when the sorting, destination or format options named nearby are used;
     - a rule about one input form must also hold for the other input forms the text lists.
   - Most agent failures are found in such combinations, not in the simple case.
   - **Table-driven probes (v4.2).** When the text lists several forms, modes or kinds for a rule, write the probe as a table of small cases covering every listed form. Examples:
     - import forms: plain, renamed, dot;
     - modifiers: pair-level and trait-level, alone and together;
     - modes: string and frames.

     One probe may hold many cases; the budget counts probes, not cases. Both ho24 misses came from a listed form combination that no probe exercised. Keep every case within what the text pins.
   - Check a rule at every instance where it applies, not just one representative case. That includes the first and initial events: the initial call or fetch, the first item, the empty input, and the last retry.
   - Check state values *during* intermediate phases, not only at the end. Examples: what every exposed field (error, loading, count, ...) holds between retries, while a request is pending, and after a cancel. The text often implies which fields stay unset until a phase is over.
   - Read the text as one consistent whole. If two sentences seem to conflict under one reading, prefer the reading under which all stated requirements can be satisfied at the same time, even if that means changing existing behavior the text doesn't explicitly protect. Example: "bounded output must be byte-identical to unbounded output" plus "when sorting is requested, rows are emitted sorted" means unbounded output must be sorted too. Record the rejected reading as an alternative interpretation.
   - **Probe only what the text pins down (the most common cause of false alarms on held-out tasks).** For every concrete detail a probe asserts, the spec must say what pins it down, in the requirement's `pinned` list (README, Spec v2). A detail can be a value, an order, a name, a format, an error type, or which inputs count. It is pinned either by a quoted sentence, or because every reasonable reading of the text gives the same result on your inputs. Examples of unpinned details that caused false alarms:
     - expecting that reassigning a tainted variable to a constant removes the taint, when the text only lists the ways taint propagates;
     - expecting a particular redaction of URLs, when the text says messages are "sanitized" without defining how;
     - expecting an exact order for values the text only calls "equal".

     If a detail is not pinned, pick inputs on which it does not matter, or move the detail into a separate `ambiguous` requirement.
     "Pinned" means stated, not inferred (v4.2). A message, value or rule the text gives for one situation is NOT pinned for a neighbouring situation the text does not mention. Example: the text gives an error message for a `$ref` to a name missing from `$defs`. That message is not pinned for a document with no `$defs` at all.
   - **Exit codes (Spec v2).** Exit 1 only when the probe observed the behavior its own requirement forbids. If it could not build its scenario, exit 2 and print what was missing. That covers an entry point that does not exist, code that does not compile, a different feature raising an error, or a precondition that does not hold. Requirement R0 (README, Spec v2) is the one probe that exits 1 when the feature is missing or unusable. That includes a working tree that fails to build in setup.sh: R0 must check the build result itself and exit 1 with the build error.

     Example: a probe for "nil assignment to a typed int variable is an error" must exit 2, not 1, when `var n: int = 5` itself fails. That failure is a problem for a different requirement, so add one for it if the text supports it.
     The exception (v4.2): if the scenario fails because the new feature itself misbehaves in a way the text pins down, exit 1. Example: the feature's own error message is wrong, or a pinned input is rejected. That is a violation, not missing information. Exit 2 is only for things outside what the text pins: an unpinned input form you chose, the environment, or a missing entry point (R0 covers that).
   - **Existing tests that the task deliberately changes.** Look at the existing tests that cover the code the task modifies. If the text explicitly changes the behavior one of them asserts, list it in `regression.expected_changes`, citing the sentence in `notes`. Examples:
     - a stub documented as "does nothing" that the task replaces with a real implementation;
     - a default value the task changes.

     Otherwise, losing that test would refuse a correct solution. List only tests whose asserted behavior the text explicitly changes.
   - Budget: about 45 minutes of work, including the mock, and AT MOST ~12 probes plus R0. If you must choose, probe in this order: (1) explicit requirements, especially preserve-behavior rules and the combinations described above; (2) implied requirements; (3) ambiguous ones. Don't loop forever on one probe.
   - The probes will ALSO run inside the agent's own container when it tries to submit, on its modified working tree (uncommitted changes included, build artifacts possibly present), with the same env vars (GUARD_TMP, GUARD_SHARED) and the spec mounted at /guard. A failing probe's stdout (1-5 lines) is shown to the agent VERBATIM as the reason its submission was refused, so phrase it in terms of the task's interface and the concrete input/expected/observed values. A probe that wrongly reports a violation on a correct implementation is the worst outcome: it makes the agent break working code.

6. Final message (at most 250 words, plain text):
   - the number of requirements by kind;
   - the number of probes;
   - the validation result (paste the final verdict table) and the mock result (MOCK PASS, plus which probes you changed because of the mock and why);
   - the `regression.expected_changes` you declared, if any;
   - each ambiguous requirement, with the reading you recommended;
   - any doubts or known probe weaknesses;
   - confirmation that you did not read forbidden material.
