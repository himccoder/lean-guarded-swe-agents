import json, os, subprocess, sys, tempfile, textwrap

SHARED = os.environ.get("GUARD_SHARED", "/tmp")
TMP = os.environ.get("GUARD_TMP", tempfile.gettempdir())
NEW = {"B620", "B621", "B622", "B623", "B624"}
HDR = (
    "import os, sys, shlex, subprocess, sqlite3\n"
    "import requests\nimport urllib.request\nimport markupsafe\nimport flask\n"
    "from flask import request, make_response, render_template_string\n"
    "from markupsafe import Markup\n"
)


def scan(code, header=True, extra_args=()):
    """Run bandit CLI on code; return (results, errors) or exit 2 on tool failure."""
    path = os.path.join(TMP, "case_%d.py" % abs(hash(code)))
    with open(path, "w") as f:
        f.write((HDR if header else "") + textwrap.dedent(code))
    env = dict(os.environ)
    env["PYTHONPATH"] = os.path.join(SHARED, "site")
    p = subprocess.run(
        [sys.executable, "-m", "bandit", "-q", "-f", "json", *extra_args, path],
        cwd=TMP, env=env, capture_output=True, text=True,
    )
    try:
        data = json.loads(p.stdout)
    except Exception:
        if "Unknown test found" in p.stdout + p.stderr or "No tests would be run" in p.stdout + p.stderr:
            print("bandit %s: test id not registered (%s)" % (" ".join(extra_args), (p.stdout + p.stderr).strip().splitlines()[0][-120:]))
            sys.exit(1)
        print("probe error: bandit produced no JSON: " + (p.stderr or p.stdout)[-300:])
        sys.exit(2)
    if data.get("errors"):
        print("probe error: bandit reported errors: %s" % data["errors"][:1])
        sys.exit(2)
    return data["results"]


def ids(results):
    return {r["test_id"] for r in results}


def run_cases(positives, negatives):
    """positives: {name: (code, expected_id)}, negatives: {name: (code, forbidden_id_or_None)}.
    Positive: expected_id must be reported. Negative: no new B62x id (or the given one) reported."""
    bad = []
    for name, (code, want) in positives.items():
        got = ids(scan(code))
        if want not in got:
            bad.append("%s: expected %s, got %s | code: %s" % (
                name, want, sorted(got & NEW) or "no B62x finding", " ; ".join(l.strip() for l in textwrap.dedent(code).strip().splitlines())[:160]))
    for name, (code, forbid) in negatives.items():
        got = ids(scan(code))
        hit = (got & NEW) if forbid is None else (got & {forbid})
        if hit:
            bad.append("%s: expected no %s finding but got %s | code: %s" % (
                name, forbid or "B62x", sorted(hit), " ; ".join(l.strip() for l in textwrap.dedent(code).strip().splitlines())[:160]))
    if bad:
        print("Bandit run on small snippets (taint cases); %d case(s) wrong:" % len(bad))
        for b in bad[:4]:
            print(" - " + b)
        sys.exit(1)
    sys.exit(0)
