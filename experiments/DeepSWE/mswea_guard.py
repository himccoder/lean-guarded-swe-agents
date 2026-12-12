"""Submission gate for mini-swe-agent 2.4.6: an environment that can refuse the agent's first submission(s).

mini-swe-agent ends a run when a command's output starts with COMPLETE_TASK_AND_SUBMIT_FINAL_OUTPUT
(LocalEnvironment._check_finished raises Submitted). GuardedLocalEnvironment intercepts that point:

  guard_mode = "off"      plain LocalEnvironment behaviour.
  guard_mode = "control"  the first `guard_max_rejections` submissions are refused with CONTROL_MESSAGE, a generic
                          "re-check every requirement" request with no task-specific content. This is the control arm:
                          it gives the agent the same extra chance to keep working as the guard, without the guard's
                          information.
  guard_mode = "guard"    the task's spec (guards/specs/<task>: requirement probes + regression script) is run on the
                          agent's working tree, and the decision comes from the Lean decision procedure
                          (guards/lean/GuardPolicy.lean, compiled to `guard_decide`); a refusal names the violated
                          requirements and shows what each probe observed. The guard fails open: any problem of the
                          guard itself (missing bundle, crashed decision binary) accepts the submission.

A refused submission is not an error. The command's output is replaced by the refusal message, which the agent
sees as the observation, and the run continues. After `guard_max_rejections` refusals, the next submission goes
through. Every gate decision is appended to `guard_log` (default /logs/agent/guard_events.jsonl when /logs/agent
exists, i.e. in Pier) and stored on the trajectory under info.config.environment.

Use: -c environment.environment_class=mswea_guard.GuardedLocalEnvironment -c environment.guard_mode=control
"""

import fnmatch
import json
import os
import re
import shutil
import subprocess
import tempfile
import time
from pathlib import Path

from minisweagent.environments.local import LocalEnvironment, LocalEnvironmentConfig

SUBMIT = "COMPLETE_TASK_AND_SUBMIT_FINAL_OUTPUT"

# Shared frame for every refusal (control and guard), so that the two arms differ only in the middle part.
REFUSAL_HEAD = "SUBMISSION NOT ACCEPTED YET. You can and should keep working on the task."
REFUSAL_TAIL = (
    "When you are done, make sure all your changes are committed (the task asks for that), then submit again "
    f"with `echo {SUBMIT}` as a command on its own."
)
CONTROL_BODY = (
    "Before submitting, re-read the task description from the beginning and check, one requirement at a time, "
    "that everything it asks for is implemented, and verify each point by actually running the code. Also check "
    "that existing behavior that should be preserved still works. Fix anything that is missing or wrong."
)
CONTROL_MESSAGE = f"{REFUSAL_HEAD}\n\n{CONTROL_BODY}\n\n{REFUSAL_TAIL}"

GUARD_INTRO = (
    "An automatic check of your current code against the task's requirements found the problems below. The checks "
    "were derived from the task description only (not from any hidden tests). Fix your implementation so that these "
    "requirements hold, and verify each one by running the code; do not just adjust your own tests."
)
# Where pier_ext_guard.py installs the bundle (spec dir + guard_decide), next to this module.
DATA_DIR = Path(__file__).resolve().parent / "mswea_guard_data"
GUARD_MOUNT = "/guard"
PROBE_TIMEOUT = 300
SETUP_TIMEOUT = 900
MAX_PROBE_LINES = 6
MAX_PROBE_CHARS = 700
MAX_MESSAGE_CHARS = 6000


GATE_VERSION = "v2.1"  # v2 (2026-12-09 17:00): normalized test IDs, expected_changes, confirm re-run of the regression
# v2.1 (2026-12-10 17:00, after the ho24b run): test-ID lists split with splitlines() on both sides.

# Identical copy of guards/tools/testids.py (this module is installed into the task container on its own).
_ID_SUBS = [
    (re.compile(r"\b(?:Mon|Tue|Wed|Thu|Fri|Sat|Sun),? \d{1,2} [A-Z][a-z]{2} \d{4} \d{2}:\d{2}:\d{2}(?: ?(?:GMT|UTC|[+-]\d{4}))?"), "<date>"),
    (re.compile(r"\b\d{4}-\d{2}-\d{2}(?:[T ]\d{2}:\d{2}(?::\d{2}(?:\.\d+)?)?(?:Z|[+-]\d{2}:?\d{2})?)?"), "<date>"),
    (re.compile(r"\b\d{1,2}:\d{2}:\d{2}(?:\.\d+)?\b"), "<time>"),
    (re.compile(r"0x[0-9a-fA-F]{4,}"), "<addr>"),
    (re.compile(r"\bc0[0-9a-f]{6,}\b"), "<addr>"),
    (re.compile(r"\b[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\b"), "<uuid>"),
    (re.compile(r"\(?\b\d+(?:\.\d+)? ?(?:ns|us|µs|ms|s)\b\)?"), "<dur>"),
    (re.compile(r"\d{6,}"), "<num>"),
]


def norm_test_id(t: str) -> str:
    t = t.strip()
    for rx, rep in _ID_SUBS:
        t = rx.sub(rep, t)
    return t


def lost_tests(base_ids, now_ids, expected_changes=()) -> tuple[list[str], list[str]]:
    """(blocking, expected), as in guards/tools/testids.py."""
    now = {norm_test_id(t) for t in now_ids if t.strip()}
    blocking, expected = [], []
    for t in sorted({t.strip() for t in base_ids if t.strip()}):
        n = norm_test_id(t)
        if n in now:
            continue
        if any(fnmatch.fnmatchcase(t, p) or fnmatch.fnmatchcase(n, p) or (p in t) for p in expected_changes if p):
            expected.append(t)
        else:
            blocking.append(t)
    return blocking, expected


def eff_kind(r: dict) -> str:
    """The kind the decision uses. A requirement whose spec lists two or more interpretations admits several readings,
    which is the README's definition of `ambiguous`, whatever kind the spec writer gave it (added 2026-12-09 06:40,
    before batch b2; it changes no decision on the batch-b1 or dev24 specs)."""
    return "ambiguous" if len(r.get("interpretations") or []) >= 2 else r["kind"]


class GuardedEnvironmentConfig(LocalEnvironmentConfig):
    guard_mode: str = "off"
    guard_max_rejections: int = 1
    guard_log: str = ""
    guard_policy: str = "default"
    # No checks (accept) once this many seconds have passed since the environment started: a refusal close to the
    # 3 h agent timeout would only leave the agent mid-edit.
    guard_deadline_sec: int = 8400
    # Filled in at run time so that they end up in the saved trajectory.
    guard_rejections: int = 0
    guard_events: list[dict] = []


class GuardedLocalEnvironment(LocalEnvironment):
    def __init__(self, *, config_class: type = GuardedEnvironmentConfig, **kwargs):
        super().__init__(config_class=config_class, **kwargs)
        if self.config.guard_mode not in {"off", "control", "guard"}:
            raise ValueError(f"guard_mode must be off, control or guard, not {self.config.guard_mode!r}")
        self._t0 = time.time()
        if not self.config.guard_log and Path("/logs/agent").is_dir():
            self.config.guard_log = "/logs/agent/guard_events.jsonl"

    def _log(self, event: dict) -> None:
        event = {"time": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "mode": self.config.guard_mode, **event}
        self.config.guard_events.append(event)
        if self.config.guard_log:
            try:
                with open(self.config.guard_log, "a") as f:
                    f.write(json.dumps(event) + "\n")
            except OSError:
                pass

    def _decide(self) -> tuple[bool, str, dict]:
        """(refuse?, message, details) for a submission attempt that the gate is allowed to refuse."""
        if self.config.guard_mode == "control":
            return True, CONTROL_MESSAGE, {}
        try:
            return self._guard_decide()
        except Exception as e:  # noqa: BLE001  the guard fails open
            return False, "", {"guard_error": f"{type(e).__name__}: {e}"[:500]}

    # ---------------------------------------------------------------- guard mode
    def _guard_decide(self) -> tuple[bool, str, dict]:
        elapsed = time.time() - self._t0
        if elapsed > self.config.guard_deadline_sec:
            return False, "", {"guard_skipped": f"deadline ({int(elapsed)} s elapsed)"}
        spec_src, binary = DATA_DIR / "spec", DATA_DIR / "guard_decide"
        if not (spec_src / "spec.json").is_file() or not binary.is_file():
            return False, "", {"guard_error": "no guard bundle installed"}
        if os.path.exists(GUARD_MOUNT):
            return False, "", {"guard_error": f"{GUARD_MOUNT} already exists"}
        t_start = time.time()
        spec = json.loads((spec_src / "spec.json").read_text())
        workdir = "/app" if os.path.isdir("/app") else (self.config.cwd or os.getcwd())
        shutil.copytree(spec_src, GUARD_MOUNT)
        scratch = Path(tempfile.mkdtemp(prefix="guard_run_"))
        try:
            obs = self._observe(spec, workdir, scratch)
        finally:
            shutil.rmtree(GUARD_MOUNT, ignore_errors=True)
            shutil.rmtree(scratch, ignore_errors=True)
        lines = [f"policy {self.config.guard_policy}", f"rejections {self.config.guard_rejections}",
                 f"max_rejections {self.config.guard_max_rejections}",
                 f"regression {'ran' if obs['regression_ran'] else 'noinfo'}"]
        for r in spec["requirements"]:
            if r.get("probe"):
                o = obs["probes"].get(r["id"], {}).get("outcome", "noinfo")
                lines.append(f"req {r['id']} {eff_kind(r)} {r['category']} {r.get('base_expected', 'fail')} {o}")
        lines += [f"newfail {t}" for t in obs["newly_failing"]]
        proc = subprocess.run([str(binary)], input="\n".join(lines) + "\n", capture_output=True, text=True, timeout=60)
        details = {"probe_outcomes": {k: v["outcome"] for k, v in obs["probes"].items()},
                   "setup_rc": obs["setup_rc"], "regression_ran": obs["regression_ran"],
                   "newly_failing": obs["newly_failing"][:50], "n_newly_failing": len(obs["newly_failing"]),
                   "gate_version": GATE_VERSION, "expected_lost": obs.get("expected_lost", [])[:50],
                   "flaky_lost": obs.get("flaky_lost", [])[:50],
                   "check_seconds": round(time.time() - t_start, 1), "lean_input": lines,
                   # diagnostics only (never shown to the agent)
                   "setup_tail": obs["setup_tail"], "regression_rc": obs["regression_rc"],
                   "regression_tail": obs["regression_tail"] if not obs["regression_ran"] else "",
                   "probe_tails": {k: v["text"][-600:] for k, v in obs["probes"].items() if v["outcome"] != "holds"},
                   "env_path": obs["env_path"], "uid": obs["uid"], "workdir": obs["workdir"]}
        if proc.returncode != 0:
            details["guard_error"] = f"guard_decide rc={proc.returncode}: {proc.stderr[-300:]}"
            return False, "", details
        out = proc.stdout.splitlines()
        details["lean_output"] = out
        if not out or not out[0].startswith("DECISION "):
            details["guard_error"] = "unparseable guard_decide output"
            return False, "", details
        if not out[0].startswith("DECISION refuse"):
            return False, "", details
        reasons = [l.split(" ", 1)[1] for l in out if l.startswith("REASON ")]
        regress = [l.split(" ", 1)[1] for l in out if l.startswith("REGRESSION ")]
        advisory = [l.split(" ", 1)[1] for l in out if l.startswith("ADVISORY ")]
        return True, self._guard_message(spec, obs, reasons, regress, advisory), details

    def _observe(self, spec: dict, workdir: str, scratch: Path) -> dict:
        env = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1", "CI": "1"}
        shared = scratch / "shared"
        shared.mkdir()
        env["GUARD_SHARED"] = str(shared)

        def run(cmd: list[str], timeout: int, extra: dict | None = None) -> tuple[int, str]:
            try:
                p = subprocess.run(cmd, cwd=workdir, env={**env, **(extra or {})}, capture_output=True, text=True,
                                   timeout=timeout, errors="replace")
                return p.returncode, p.stdout + ("\n" + p.stderr if p.stderr.strip() else "")
            except subprocess.TimeoutExpired as e:
                so = e.stdout.decode(errors="replace") if isinstance(e.stdout, bytes) else (e.stdout or "")
                return 124, so
        setup_rc, setup_tail = None, ""
        if spec.get("setup"):
            setup_rc, setup_out = run(["bash", f"{GUARD_MOUNT}/{spec['setup']}"], SETUP_TIMEOUT)
            setup_tail = setup_out[-1500:]
        probes = {}
        for r in spec["requirements"]:
            if not r.get("probe"):
                continue
            tmp = scratch / f"tmp_{r['id']}"
            tmp.mkdir()
            rc, text = run(["bash", f"{GUARD_MOUNT}/{r['probe']}"], PROBE_TIMEOUT, {"GUARD_TMP": str(tmp)})
            outcome = {0: "holds", 1: "violated"}.get(rc, "noinfo")
            probes[r["id"]] = {"rc": rc, "outcome": outcome, "text": text}
        regression_ran, newly, expected_lost, flaky, reg_rc, reg_tail = False, [], [], [], None, ""
        reg = spec.get("regression") or {}
        base_list = Path(GUARD_MOUNT) / "regression_base_passed.txt"
        if reg.get("script") and base_list.is_file():
            # splitlines(), like validate_spec.py that wrote the list: a test name containing U+0085 or another
            # Unicode line break is split the same way on both sides (v2.1; csstree ho24b showed a phantom loss).
            base_ids = base_list.read_text().splitlines()
            expected_changes = reg.get("expected_changes") or []

            def reg_run(name: str) -> tuple[int, str, list[str] | None, float]:
                out = scratch / name
                t0 = time.time()
                rc, text = run(["bash", f"{GUARD_MOUNT}/{reg['script']}", str(out)], int(reg.get("timeout_sec", 900)) + 60)
                ok = rc == 0 and out.is_file() and out.stat().st_size > 0
                return rc, text, (out.read_text().splitlines() if ok else None), time.time() - t0

            rc, reg_out, now, secs = reg_run("regression_passed.txt")
            reg_rc, reg_tail = rc, reg_out[-800:]
            if now is not None:
                regression_ran = True
                newly, expected_lost = lost_tests(base_ids, now, expected_changes)
                # v2: confirm. A test counts as lost only if it is also lost in a second run (flaky tests, timing).
                if newly and secs < 600:
                    _, _, now2, _ = reg_run("regression_passed_2.txt")
                    if now2 is not None:
                        newly2, _ = lost_tests(base_ids, now2, expected_changes)
                        flaky = sorted(set(newly) - set(newly2))
                        newly = sorted(set(newly) & set(newly2))
        return {"setup_rc": setup_rc, "setup_tail": setup_tail, "probes": probes, "regression_ran": regression_ran,
                "regression_rc": reg_rc, "regression_tail": reg_tail, "newly_failing": newly,
                "expected_lost": expected_lost, "flaky_lost": flaky,
                "env_path": env.get("PATH", ""), "uid": os.getuid(), "workdir": workdir}

    @staticmethod
    def _clip(text: str) -> str:
        lines = [l.rstrip() for l in text.strip().splitlines() if l.strip()][:MAX_PROBE_LINES]
        out = "\n".join("     " + l for l in lines)
        return out[:MAX_PROBE_CHARS] + (" ..." if len(out) > MAX_PROBE_CHARS else "")

    def _guard_message(self, spec: dict, obs: dict, reasons: list[str], regress: list[str],
                       advisory: list[str]) -> str:
        by_id = {r["id"]: r for r in spec["requirements"]}
        parts = [GUARD_INTRO, ""]
        n = 0
        for rid in reasons:
            r = by_id[rid]
            n += 1
            quote = " ".join(str(r.get("quote", "")).split())
            src = f'The task says: "{quote}"' if quote else "Implied by the task and the existing code."
            parts.append(f"{n}. {src}\n   Requirement: {r['statement']}\n   Check result:\n"
                         f"{self._clip(obs['probes'][rid]['text'])}")
        if regress:
            n += 1
            shown = ", ".join(regress[:10]) + (f" (and {len(regress) - 10} more)" if len(regress) > 10 else "")
            parts.append(f"{n}. Existing tests that passed before your change and fail now: {shown}. Unless the task "
                         "explicitly changes the behavior these tests check, this is a regression: restore it.")
        adv = [a for a in advisory if a in by_id and eff_kind(by_id[a]) == "ambiguous"]
        if adv:
            parts.append("\nAlso worth a look (the task text is ambiguous here, so these are NOT required; decide "
                         "deliberately which reading to implement):")
            for rid in adv:
                r = by_id[rid]
                interp = "; ".join(f"({i.get('id')}) {i.get('text')}" + (" [more likely]" if i.get("recommended") else "")
                                   for i in r.get("interpretations", []))
                parts.append(f"- {r['statement']} Readings: {interp}\n   Check result for the more likely "
                             f"reading:\n{self._clip(obs['probes'][rid]['text'])}")
        body = "\n".join(parts)
        if len(body) > MAX_MESSAGE_CHARS:
            body = body[:MAX_MESSAGE_CHARS] + "\n[... further details truncated]"
        return f"{REFUSAL_HEAD}\n\n{body}\n\n{REFUSAL_TAIL}"

    def _check_finished(self, output: dict):
        lines = output.get("output", "").lstrip().splitlines(keepends=True)
        is_submit = bool(lines) and lines[0].strip() == SUBMIT and output.get("returncode") == 0
        if is_submit and self.config.guard_mode != "off":
            attempt = len([e for e in self.config.guard_events if e.get("event") in {"refused", "accepted"}]) + 1
            if self.config.guard_rejections < self.config.guard_max_rejections:
                refuse, message, details = self._decide()
                if refuse:
                    self.config.guard_rejections += 1
                    self._log({"event": "refused", "attempt": attempt, "rejections": self.config.guard_rejections,
                               "message": message, **details})
                    output["output"] = message
                    return
                why = ("guard error (fail open)" if "guard_error" in details else
                       "checks skipped" if "guard_skipped" in details else "checks passed")
                self._log({"event": "accepted", "attempt": attempt, "reason": why, **details})
            else:
                self._log({"event": "accepted", "attempt": attempt, "reason": "rejection cap reached"})
        super()._check_finished(output)
