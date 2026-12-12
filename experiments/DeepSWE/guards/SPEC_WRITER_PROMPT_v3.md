You are writing a guard spec for ONE DeepSWE benchmark task: `{TASK}`.

Context: this is a research project on guarding coding agents. A weaker agent (DeepSeek Flash, via mini-swe-agent) gets the task text and must change the repository. You play the "stronger model". Your job is to turn the task text into precise requirements and executable probes. Later, the guard runs the probes on the agent's work when the agent tries to submit, and tells it what is still violated. You are NOT solving the task, and you must not implement the feature.

Working directory: /Users/himnishchhabra/Documents/Lean4Agent (use absolute paths).

1. Read `experiments/DeepSWE/guards/README.md` completely. It is the authoritative spec format and probe contract; follow it exactly.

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
   f. Iterate with `.venv-pier/bin/python -I experiments/DeepSWE/guards/tools/validate_spec.py {TASK}`; use `--only R3` or `--no-regression` for fast iterations. Finish when it prints VALIDATION PASS. For every probe expected to fail on the starting repo, check that it fails for the right reason, i.e. the feature is missing and the probe is not broken.

4. Shared machine. A benchmark run is using Docker on this laptop at the same time.
   - Never run `docker run/exec/rm/kill/stop` or `docker system/image prune` yourself; run_in_task.py and extract_repo.sh are the only ways to use containers.
   - run_in_task.py queues for a free container slot. Waiting is normal; never work around it.
   - Never kill processes you did not start.
   - Write only inside `experiments/DeepSWE/guards/specs/{TASK}/`, `tmp/guard_out/{TASK}/` and `tmp/guard_repos/{TASK}/`.

5. Quality:
   - The probes must be exactly as strict as the text and no stricter. When the text is loose, the probe is loose.
   - Test only through the interfaces the text names, plus pre-existing public API.
   - A requirement you cannot probe reliably gets `probe: null` with a reason. Don't leave a flaky probe in.
   - Be especially careful with requirements that preserve existing behavior: these are where agents break things silently. Probe them against concrete existing behavior that passes on base.
   - Requirements interact. Probe each requirement on its own, and also in combination with the other options and modes the text mentions alongside it. Examples:
     - "output identical to mode X" must also hold when the sorting, destination or format options named nearby are used;
     - a rule about one input form must also hold for the other input forms the text lists.
   - Most agent failures are found in such combinations, not in the simple case.
   - Check a rule at every instance where it applies, not just one representative case. That includes the first and initial events: the initial call or fetch, the first item, the empty input, and the last retry.
   - Check state values *during* intermediate phases, not only at the end. Examples: what every exposed field (error, loading, count, ...) holds between retries, while a request is pending, and after a cancel. The text often implies which fields stay unset until a phase is over.
   - Read the text as one consistent whole. If two sentences seem to conflict under one reading, prefer the reading under which all stated requirements can be satisfied at the same time, even if that means changing existing behavior the text doesn't explicitly protect. Example: "bounded output must be byte-identical to unbounded output" plus "when sorting is requested, rows are emitted sorted" means unbounded output must be sorted too. Record the rejected reading as an alternative interpretation.
   - Budget: about 30 minutes of work and AT MOST ~15 probes. If you must choose, probe in this order: (1) explicit requirements, especially preserve-behavior rules and the combinations described above; (2) implied requirements; (3) ambiguous ones. Don't loop forever on one probe.
   - The probes will ALSO run inside the agent's own container when it tries to submit, on its modified working tree (uncommitted changes included, build artifacts possibly present), with the same env vars (GUARD_TMP, GUARD_SHARED) and the spec mounted at /guard. A failing probe's stdout (1-5 lines) is shown to the agent VERBATIM as the reason its submission was refused, so phrase it in terms of the task's interface and the concrete input/expected/observed values. A probe that wrongly reports a violation on a correct implementation is the worst outcome: it makes the agent break working code.

6. Final message (at most 250 words, plain text):
   - the number of requirements by kind;
   - the number of probes;
   - the validation result (paste the final verdict table);
   - each ambiguous requirement, with the reading you recommended;
   - any doubts or known probe weaknesses;
   - confirmation that you did not read forbidden material.
