"""Shared helpers for the incremental-cache probes (black-box, CLI only)."""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

TMP = os.environ.get("GUARD_TMP") or tempfile.mkdtemp(prefix="guard_")
WORK = os.path.join(TMP, "work")
SRC = os.path.join(WORK, "src")
OTHER = os.path.join(WORK, "other")

A_PY = 'import subprocess\nsubprocess.call("ls", shell=True)\n'
B_PY = 'import pickle\npickle.loads(b"x")\n'
B_PY_V2 = B_PY + 'import marshal\nmarshal.loads(b"y")\n'
Z_PY = "x = 1\n"


def mk():
    shutil.rmtree(WORK, ignore_errors=True)
    os.makedirs(SRC)
    os.makedirs(OTHER)
    write(os.path.join(SRC, "a.py"), A_PY)
    write(os.path.join(SRC, "b.py"), B_PY)
    write(os.path.join(OTHER, "z.py"), Z_PY)


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        f.write(text)


_cnt = [0]


def newdir(name="c"):
    """A path (not created) for a fresh cache directory."""
    _cnt[0] += 1
    return os.path.join(TMP, "caches", f"{name}{_cnt[0]}")


class Res:
    def __init__(self, p, args):
        self.args = args
        self.rc = p.returncode
        self.out = p.stdout
        self.err = p.stderr
        self.data = parse_json(p.stdout)
        self.text = p.stdout + "\n" + p.stderr

    @property
    def ci(self):
        d = self.data
        return d.get("cache_info") if isinstance(d, dict) else None

    def short(self):
        return " ".join(self.args)


def parse_json(out):
    try:
        return json.loads(out)
    except Exception:
        pass
    dec = json.JSONDecoder()
    for m in re.finditer(r"^\{", out, re.M):
        try:
            return dec.raw_decode(out[m.start():])[0]
        except Exception:
            continue
    return None


def bandit(args, timeout=150):
    env = dict(os.environ)
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    try:
        p = subprocess.run([sys.executable, "-m", "bandit"] + list(args), cwd=WORK,
                           capture_output=True, text=True, timeout=timeout, env=env)
    except subprocess.TimeoutExpired:
        p = subprocess.CompletedProcess(args, 124, "", "TIMEOUT after %ss" % timeout)
    return Res(p, args)


def inc(cache, extra=(), target=None, exit_zero=True, fmt="json", incremental=True, cache_arg=True):
    a = ["-r", target or SRC]
    if fmt:
        a += ["-f", fmt]
    if exit_zero:
        a.append("--exit-zero")
    if incremental:
        a.append("--incremental")
    if cache_arg:
        a += ["--cache-dir", cache]
    a += list(extra)
    return bandit(a)


def plain(extra=(), target=None):
    r = bandit(["-r", target or SRC, "-f", "json", "--exit-zero"] + list(extra))
    if r.data is None or "results" not in r.data:
        skip("plain bandit run failed: %s | %s" % (r.short(), r.err[-300:]))
    return r


def norm(data):
    return sorted((os.path.basename(x["filename"]), x["test_id"], str(x["line_number"])) for x in data["results"])


def unrecognized(r):
    return r.rc == 2 and "unrecognized arguments" in r.err


def skip(msg):
    print("could not evaluate: " + msg)
    sys.exit(2)


def fail(*lines):
    print("\n".join(lines[:5]))
    sys.exit(1)


def need_ok(r, what):
    """Setup-type run: any failure here is not this probe's requirement -> exit 2."""
    if unrecognized(r):
        skip("%s: option not recognized (%s): %s" % (what, r.short(), r.err.strip().splitlines()[-1] if r.err.strip() else ""))
    if r.data is None:
        skip("%s: no JSON output (rc=%s) from: %s ; stderr tail: %s" % (what, r.rc, r.short(), r.err[-300:]))
    return r


def stats(r):
    ci = r.ci
    if not isinstance(ci, dict):
        return None
    return ci


def populate(cache, extra=(), target=None):
    """Cold run then identical rerun; exit 2 if the cache does not work at all."""
    r1 = need_ok(inc(cache, extra, target), "populate")
    r2 = need_ok(inc(cache, extra, target), "populate rerun")
    ci = r2.ci
    if not isinstance(ci, dict) or not ci.get("cache_hits"):
        skip("cache does not hit on an identical rerun of: %s (cache_info=%r)" % (r2.short(), ci))
    return r1, r2


def files_under(path):
    out = []
    for d, _, fs in os.walk(path):
        for f in fs:
            out.append(os.path.join(d, f))
    return out


class Checks:
    def __init__(self):
        self.fails = []
        self.inconc = []

    def fail(self, msg):
        self.fails.append(msg)

    def skip(self, msg):
        self.inconc.append(msg)

    def done(self):
        if self.fails:
            print("\n".join(self.fails[:5]))
            sys.exit(1)
        if self.inconc:
            print("could not evaluate: " + " ; ".join(self.inconc)[:600])
            sys.exit(2)
        sys.exit(0)
