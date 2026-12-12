"""Decide which NEW (untracked) files the agent created belong in the submitted patch.

Why this exists: the original harness extracts the patch with `git add -u`,
which silently drops newly created files. In our SWE-Bench-Pro subset 30/50
gold patches create new files, so `git add -u` would score correct fixes as
failures. We instead include new files, except those that are clearly not part
of a source fix:
  * test files -- the official eval applies the hidden test patch AFTER the
    model patch, so an agent-written test file at the same path would make
    that apply fail;
  * the agent's scratch artifacts (reproduction scripts, patch dumps);
  * files the AgentSPEX harness itself writes under the repo cwd
    (outputs/<workflow>/step-N-output.txt, tmp/runs/... logs).
"""
import re
from pathlib import PurePosixPath

_TEST_DIR = re.compile(r"(^|/)(tests?|testing)(/|$)")
_SCRATCH_ROOT = re.compile(r"^(reproduce|repro|debug|scratch|check|verify|temp|tmp)[\w\-]*\.(py|sh|txt|log|json)$", re.I)
_GO_JS_TEST = re.compile(r"_test\.go$|(^|/)(__tests__|__mocks__)/|\.(test|spec)\.(js|jsx|ts|tsx|mjs|cjs)$")
_HARNESS_DIRS = re.compile(r"^(outputs|tmp)/")
_SCRATCH_ANY = re.compile(r"\.(diff|patch|orig|rej|pyc|log)$|(^|/)patch\.txt$|(^|/)__pycache__/", re.I)


def keep_new_file(path: str) -> bool:
    p = PurePosixPath(path)
    name = p.name
    if _HARNESS_DIRS.match(path):
        return False
    if _TEST_DIR.search(path):
        return False
    if name.startswith("test_") or name.endswith("_test.py") or name == "conftest.py":
        return False
    if _GO_JS_TEST.search(path):  # Go *_test.go / testdata, JS/TS *.test.* / *.spec.* / __tests__ / __mocks__
        return False
    if len(p.parts) == 1 and _SCRATCH_ROOT.match(name):
        return False
    if _SCRATCH_ANY.search(path):
        return False
    return True
