"""Shared helpers for the guard probes (run with cwd = repo root)."""
import json
import os
import shutil
import subprocess
import sys
import tempfile

REPO = os.getcwd()
TMP = os.environ.get("GUARD_TMP") or tempfile.mkdtemp()
NEW_IDS = ["B620", "B621", "B622", "B623", "B624"]

SQL = (
    "import sqlite3\nimport os\nimport sys\nfrom flask import request\n"
    "conn = sqlite3.connect(':memory:')\ncursor = conn.cursor()\n"
)


def die2(msg):
    print(msg)
    sys.exit(2)


_ep = None


def overlay():
    """Entry-point metadata generated from the working tree's setup.cfg, so
    that plugins registered there are loadable even if the package was not
    reinstalled. Returns a directory for PYTHONPATH or None."""
    global _ep
    if _ep is not None:
        return _ep or None
    ep = os.path.join(TMP, "ep")
    src = os.path.join(TMP, "src")
    try:
        os.makedirs(ep, exist_ok=True)
        shutil.copytree(
            REPO,
            src,
            ignore=shutil.ignore_patterns(
                ".git", "*.pyc", "__pycache__", "node_modules"
            ),
        )
        env = dict(os.environ, PBR_VERSION="1.9.5.dev3")
        subprocess.run(
            [sys.executable, "setup.py", "-q", "egg_info", "-e", ep],
            cwd=src,
            env=env,
            capture_output=True,
            text=True,
            timeout=200,
        )
    except Exception:
        pass
    _ep = ep if os.path.isdir(os.path.join(ep, "bandit.egg-info")) else ""
    return _ep or None


def env():
    e = dict(os.environ)
    ep = overlay()
    if ep:
        e["PYTHONPATH"] = ep + os.pathsep + e.get("PYTHONPATH", "")
    e["PYTHONDONTWRITEBYTECODE"] = "1"
    return e


def loaded_ids():
    r = subprocess.run(
        [
            sys.executable,
            "-c",
            "import bandit.core.extension_loader as e;"
            "print(' '.join(sorted(e.MANAGER.plugins_by_id)))",
        ],
        cwd=REPO,
        env=env(),
        capture_output=True,
        text=True,
    )
    if r.returncode != 0:
        die2("could not load bandit plugins: " + r.stderr[-300:])
    return set(r.stdout.split())


def require_plugins(ids, exit_code=2):
    have = loaded_ids()
    missing = [i for i in ids if i not in have]
    if missing:
        print(
            "plugin(s) %s not registered as bandit.plugins entry points "
            "(setup.cfg) / missing test_id" % ", ".join(missing)
        )
        sys.exit(exit_code)


_n = [0]


def scan(cases):
    """cases: dict name -> source code. Returns dict name -> list of issue
    dicts (bandit JSON results)."""
    _n[0] += 1
    d = os.path.join(TMP, "cases%d" % _n[0])
    os.makedirs(d)
    for name, code in cases.items():
        with open(os.path.join(d, name + ".py"), "w") as f:
            f.write(code)
    r = subprocess.run(
        [sys.executable, "-m", "bandit", "-f", "json", "-q", "-r", d],
        cwd=REPO,
        env=env(),
        capture_output=True,
        text=True,
        timeout=280,
    )
    try:
        data = json.loads(r.stdout)
    except Exception:
        die2("bandit produced no JSON: " + (r.stderr or r.stdout)[-300:])
    if data.get("errors"):
        die2("bandit reported errors: %s" % str(data["errors"])[:300])
    out = {name: [] for name in cases}
    for it in data.get("results", []):
        base = os.path.basename(it["filename"])[:-3]
        out.setdefault(base, []).append(it)
    return out


def hit(results, name, tid):
    return [i for i in results.get(name, []) if i["test_id"] == tid]


def run_cases(cases, tid):
    """cases: list of (name, desc, code, expect_flag). Returns (results,
    list of failure strings)."""
    res = scan({c[0]: c[2] for c in cases})
    bad = []
    for name, desc, code, want in cases:
        got = bool(hit(res, name, tid))
        if got != want:
            bad.append(
                "%s: %s -> expected %s %s, got %s"
                % (
                    name,
                    desc,
                    "a" if want else "no",
                    tid + " finding",
                    "none" if want else "one",
                )
            )
    return res, bad


def report(bad, total, what):
    if not bad:
        sys.exit(0)
    print("%s: %d of %d cases wrong" % (what, len(bad), total))
    for b in bad[:4]:
        print(b[:300])
    sys.exit(1)
