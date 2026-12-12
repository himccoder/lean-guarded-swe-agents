"""Shared helpers for the bandit nosec-directive probes.

Each fixture is scanned twice through the pre-existing public BanditManager API
(the same way tests/functional/test_functional.py drives bandit):
  * the "universe" run: the same source with every "nosec" spelled "xxxxx",
    i.e. all findings with no suppression at all (independent of nosec handling);
  * the real run.
The expected real result is the universe minus the findings the probe says must
be suppressed.  Findings are compared as (line, test_id) multisets.
"""
import collections
import os
import re
import sys
import tempfile
import logging

# bandit logs warnings such as "Test in comment: ... is not a test name or id"
# to stderr; keep probe output to the verdict lines only.
logging.disable(logging.CRITICAL)


def _probe_error(etype, value, tb):
    """An exception in the probe itself means "could not evaluate" (exit 2)."""
    import traceback
    traceback.print_exception(etype, value, tb, file=sys.stderr)
    print(f"probe error (not a verdict on the change): {etype.__name__}: {value}")
    sys.stdout.flush()
    sys.stderr.flush()
    os._exit(2)


sys.excepthook = _probe_error

ALL = None  # "all tests" marker in suppression specs

_failures = []
_last = {}


def _bandit():
    try:
        from bandit.core import config as b_config
        from bandit.core import manager as b_manager
    except Exception as e:  # bandit itself is the interface under test
        print(f"cannot import bandit.core.manager/config: {e!r}")
        sys.exit(1)
    return b_config, b_manager


def scan(files, ignore_nosec=False, ignore_via="attr"):
    """files: dict name -> source.  Returns (findings, metrics, skipped).

    findings: dict name -> Counter((line, test_id))
    metrics:  dict name -> (nosec, skipped_tests); key "_totals" too
    skipped:  list of (fname, reason) bandit reported as skipped
    """
    b_config, b_manager = _bandit()
    d = tempfile.mkdtemp(dir=os.environ.get("GUARD_TMP") or None)
    paths = []
    for name, src in files.items():
        p = os.path.join(d, name)
        with open(p, "w") as f:
            f.write(src)
        paths.append(p)
    conf = b_config.BanditConfig()
    if ignore_via == "ctor":
        mgr = b_manager.BanditManager(conf, "file", ignore_nosec=ignore_nosec)
    else:
        mgr = b_manager.BanditManager(conf, "file")
        mgr.ignore_nosec = ignore_nosec  # as tests/functional does
    mgr.discover_files(paths, True)
    mgr.run_tests()
    findings = {name: collections.Counter() for name in files}
    for i in mgr.get_issue_list():
        findings[os.path.basename(i.fname)][(i.lineno, i.test_id)] += 1
    metrics = {}
    for p in paths:
        m = mgr.metrics.data.get(p, {})
        metrics[os.path.basename(p)] = (m.get("nosec"), m.get("skipped_tests"))
    t = mgr.metrics.data["_totals"]
    metrics["_totals"] = (t.get("nosec"), t.get("skipped_tests"))
    skipped = [(os.path.basename(str(a)), b) for a, b in mgr.get_skipped()]
    return findings, metrics, skipped


def neutralize(src):
    return re.sub("nosec", "xxxxx", src, flags=re.IGNORECASE)


def _covered(line, test, supp):
    for lines, tests in supp:
        if isinstance(lines, int):
            lines = [lines]
        if line in lines and (tests is ALL or test in tests):
            return True
    return False


def fail(msg):
    _failures.append(msg)


def _near(src_lines, l):
    """Describe the closest nosec comment at or above fixture line l."""
    for k in range(min(l, len(src_lines)), 0, -1):
        t = src_lines[k - 1]
        i = t.find("#")
        if i >= 0 and re.search("nosec", t[i:], re.IGNORECASE):
            return f" (closest nosec comment at/above: line {k} `{t[i:].strip()}`)"
    return ""


def lines(*ls):
    """Build a fixture: line i of the file is ls[i-1]."""
    return "\n".join(ls) + "\n"


P = "subprocess.Popen('ls *', shell=True)"  # B607 (call line) + B602 (shell= line)
PE = "subprocess.Popen('ls *', shell=True, env=eval('{}'))"  # B607 + B602 + B307


def scan_cli(src, args=()):
    """Run the bandit CLI (json output) on src; return Counter((line, test_id))."""
    import json
    import subprocess
    d = tempfile.mkdtemp(dir=os.environ.get("GUARD_TMP") or None)
    f = os.path.join(d, "fixture.py")
    out = os.path.join(d, "out.json")
    with open(f, "w") as fh:
        fh.write(src)
    r = subprocess.run([sys.executable, "-m", "bandit", "-q", "-f", "json",
                        "-o", out, *args, f], capture_output=True, text=True)
    if r.returncode not in (0, 1) or not os.path.exists(out):
        return None, f"bandit CLI exit {r.returncode}: {r.stderr.strip()[-300:]}"
    data = json.load(open(out))
    c = collections.Counter()
    for res in data.get("results", []):
        c[(res["line_number"], res["test_id"])] += 1
    return c, data.get("metrics", {}).get("_totals", {})


def check(label, src, supp, metrics=None, need=(), ignore_nosec=False,
          ignore_via="attr", extra_files=None, dontcare=()):
    """Scan `src` (as fixture.py) and compare with expectations.

    supp: list of (line or lines, tests or ALL): findings at those lines for
          those tests must be suppressed; every other finding must be reported.
    metrics: optional (nosec, skipped_tests) expected for this file.
    need: (line, test) findings the unsuppressed fixture must produce
          (sanity check of the fixture itself; missing -> exit 2).
    """
    files = {"fixture.py": src}
    files.update(extra_files or {})
    uni, _, _ = scan({k: neutralize(v) for k, v in files.items()})
    for (l, t) in need:
        if uni["fixture.py"][(l, t)] == 0:
            print(f"[{label}] probe fixture problem: no {t} finding at line {l} "
                  f"even without any nosec comment")
            sys.exit(2)
    for lines, tests in supp:
        ls = [lines] if isinstance(lines, int) else list(lines)
        if not any(l in ls and (tests is ALL or t in tests)
                   for (l, t) in uni["fixture.py"]):
            print(f"[{label}] probe fixture problem: suppression spec "
                  f"{ls}/{tests} matches no finding")
            sys.exit(2)
    got, met, skipped = scan(files, ignore_nosec=ignore_nosec,
                             ignore_via=ignore_via)
    if skipped:
        fail(f"[{label}] bandit skipped the fixture: {skipped}")
        return
    src_lines = src.splitlines()
    exp = collections.Counter()
    for (l, t), n in uni["fixture.py"].items():
        if not _covered(l, t, supp):
            exp[(l, t)] = n
    act = collections.Counter(got["fixture.py"])
    for k in list(exp) + list(act):
        if k[0] in dontcare:
            exp.pop(k, None)
            act.pop(k, None)
    bad = []
    for key in sorted(set(exp) | set(act)):
        l, t = key
        code = src_lines[l - 1].strip() if 0 < l <= len(src_lines) else ""
        if exp[key] > act[key]:
            bad.append(f"line {l} `{code}`: {t} finding expected REPORTED but "
                       f"was suppressed{_near(src_lines, l)}")
        elif act[key] > exp[key]:
            bad.append(f"line {l} `{code}`: {t} finding expected SUPPRESSED but "
                       f"was reported{_near(src_lines, l)}")
    for b in bad[:3]:
        fail(f"[{label}] {b}")
    if len(bad) > 3:
        fail(f"[{label}] ... and {len(bad) - 3} more mismatching findings")
    if metrics is not None and not bad and not dontcare:
        m = met["fixture.py"]
        if tuple(m) != tuple(metrics):
            fail(f"[{label}] metrics for the file: expected nosec={metrics[0]}, "
                 f"skipped_tests={metrics[1]}; got nosec={m[0]}, "
                 f"skipped_tests={m[1]}")
    _last["exp"] = exp
    for name in (extra_files or {}):
        if got[name] != uni[name]:
            fail(f"[{label}] findings in {name} changed although it contains "
                 f"no nosec comments: expected {sorted(uni[name])}, got "
                 f"{sorted(got[name])}")


def finish(context):
    if _failures:
        print(context)
        for f in _failures[:4]:
            print(f)
        sys.exit(1)
    sys.exit(0)
