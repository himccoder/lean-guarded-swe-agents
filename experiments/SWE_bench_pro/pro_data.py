"""Shared access to the SWE-Bench-Pro subset rows and per-instance eval scripts."""
import json
import urllib.request
from pathlib import Path
from typing import Dict

import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_DATASET = REPO_ROOT / "data" / "SWE_bench_pro_python50"
RUN_SCRIPTS_URL = "https://raw.githubusercontent.com/scaleapi/SWE-bench_Pro-os/main/run_scripts/{iid}/{name}"

# Generic, repo-level test commands shown to the agent as `regression_test_cmd`.
# These are the repos' standard ways of running unit tests (the analogue of the
# SWE-bench-Verified `test_cmd` spec) and contain NO instance-specific or gold
# information (no FAIL_TO_PASS ids, no test-patch content).
REGRESSION_TEST_CMD = {
    "ansible/ansible": "cd /app && python bin/ansible-test units --python 3.11 <path/to/test_file.py>",
    "internetarchive/openlibrary": "cd /app && PYTHONPATH=/app OL_CONFIG=/app/conf/openlibrary.yml pytest <path/to/test_file.py>",
    "qutebrowser/qutebrowser": "cd /app && QT_QPA_PLATFORM=offscreen python -m pytest <path/to/test_file.py>",
    # Go / JS: generic per-repo commands taken from the official run_scripts (no gold test names)
    "gravitational/teleport": "cd /app && go test -timeout=10m -v ./<pkg/dir>/...",
    "flipt-io/flipt": "cd /app && go test -v ./<pkg/dir>/...",
    "future-architect/vuls": "cd /app && go test -short -v ./<pkg/dir>/...",
    "navidrome/navidrome": "cd /app && go test -tags netgo -v ./<pkg/dir>/...",
    "element-hq/element-web": "cd /app && npx jest --verbose <path/to/file.test.ts>",
    "protonmail/webclients": "cd /app && yarn workspace <workspace-name> test --runInBand --ci <path/to/file.test.ts>",
    "NodeBB/NodeBB": "cd /app && npx mocha <test/file.js>  (needs redis-server running: redis-server --daemonize yes)",
    "tutao/tutanota": "cd /app/test && node test",
}

_ROWS: Dict[str, dict] = {}


def load_rows(dataset_dir: Path = DEFAULT_DATASET) -> Dict[str, dict]:
    global _ROWS
    if not _ROWS:
        df = pd.read_parquet(Path(dataset_dir) / "test.parquet")
        _ROWS = {r["instance_id"]: r for r in df.to_dict(orient="records")}
    return _ROWS


def row(instance_id: str) -> dict:
    return load_rows()[instance_id]


def row_by_image(image: str) -> dict:
    for r in load_rows().values():
        if r["docker_image"] == image:
            return r
    raise KeyError(image)


def as_list(v):
    if isinstance(v, str):
        return json.loads(v)
    return list(v)


def eval_scripts_dir(instance_id: str, dataset_dir: Path = DEFAULT_DATASET) -> Path:
    """Return a local dir holding the official run_script.sh + parser.py (cached)."""
    d = Path(dataset_dir) / "run_scripts" / instance_id
    d.mkdir(parents=True, exist_ok=True)
    for name in ("run_script.sh", "parser.py"):
        f = d / name
        if not f.exists() or f.stat().st_size == 0:
            url = RUN_SCRIPTS_URL.format(iid=instance_id, name=name)
            with urllib.request.urlopen(url, timeout=60) as resp:
                f.write_bytes(resp.read())
    return d


# ---- SWE-bench Pro V2 verifier (the authoritative grader for the V2 dataset/images) ----
# v2/tasks/<id>/tests/{test.sh,run_script.sh,parser.py,config.json,test_patch.patch}
# NOTE: run_scripts/ above is the *v1* pipeline and must not be used to grade V2.
V2_TESTS_URL = "https://raw.githubusercontent.com/scaleapi/SWE-bench_Pro-os/main/v2/tasks/{iid}/tests/{name}"
V2_TEST_FILES = ("test.sh", "run_script.sh", "parser.py", "config.json", "test_patch.patch")
V2_CACHE = REPO_ROOT / "data" / "SWE_bench_pro_v2_tasks"


def v2_tests_dir(instance_id: str) -> Path:
    """Return a local dir holding the official V2 verifier files for this task (cached)."""
    d = V2_CACHE / instance_id / "tests"
    d.mkdir(parents=True, exist_ok=True)
    for name in V2_TEST_FILES:
        f = d / name
        if not f.exists() or f.stat().st_size == 0:
            url = V2_TESTS_URL.format(iid=instance_id, name=name)
            with urllib.request.urlopen(url, timeout=60) as resp:
                f.write_bytes(resp.read())
    return d


def parse_test_list(v):
    """config.json lists may be real lists, JSON strings, or Python-literal strings."""
    import ast
    if isinstance(v, list):
        return v
    if isinstance(v, str):
        try:
            return json.loads(v)
        except json.JSONDecodeError:
            try:
                return ast.literal_eval(v)
            except (ValueError, SyntaxError):
                return []
    return []
