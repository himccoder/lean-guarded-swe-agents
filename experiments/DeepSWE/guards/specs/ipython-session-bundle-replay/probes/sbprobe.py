"""Probes for the ipython-session-bundle-replay task.

Usage (from a probes/R<n>.sh wrapper, cwd /app):  python /guard/probes/sbprobe.py R<n>
Exit 0 = requirement holds, 1 = violated (1-5 lines on stdout), 2 = could not evaluate.

Everything the IPython shell prints while a probe runs goes to $GUARD_TMP/shell_output.log, so that stdout carries
only the verdict. All bundles and fixtures live in $GUARD_TMP. Only the interfaces named in the task are used:
the %session_bundle magic, InteractiveShell.start_session_bundle / stop_session_bundle / session_bundle_status, and
the helpers of IPython.core.sessionbundle; bundle contents are read with zipfile + json.
"""

import datetime
import importlib
import json
import os
import pathlib
import platform
import sys
import traceback
import zipfile

TMP = pathlib.Path(os.environ.get("GUARD_TMP") or "/tmp/guard_sbprobe")
TMP.mkdir(parents=True, exist_ok=True)
_OUT = None
RED = "<redacted>"


class Violation(Exception):
    pass


class CannotEval(Exception):
    pass


def fail(*lines):
    raise Violation(list(lines))


class Soft:
    """Collects several violations so one run reports them together."""

    def __init__(self):
        self.msgs = []

    def check(self, cond, msg):
        if not cond:
            self.msgs.append(msg)
        return bool(cond)

    def done(self):
        if self.msgs:
            extra = len(self.msgs) - 4
            raise Violation(self.msgs[:4] + ([f"... and {extra} more violation(s) of this requirement"] if extra > 0 else []))


def short(x, n=160):
    s = repr(x)
    return s if len(s) <= n else s[: n - 3] + "..."


# ----------------------------------------------------------------------------------------------- shell + interfaces
_SHELL = None


def shell():
    global _SHELL
    if _SHELL is None:
        os.environ["IPYTHONDIR"] = str(TMP / "ipythondir")
        try:
            from traitlets.config import Config
            from IPython.core.interactiveshell import InteractiveShell
        except Exception as e:  # noqa: BLE001
            fail(f"importing IPython.core.interactiveshell failed: {type(e).__name__}: {e}")
        c = Config()
        c.HistoryManager.hist_file = ":memory:"
        c.InteractiveShell.colors = "nocolor"
        c.InteractiveShell.autocall = 0
        try:
            _SHELL = InteractiveShell.instance(config=c)
        except Exception as e:  # noqa: BLE001
            fail(f"creating an InteractiveShell failed: {type(e).__name__}: {e}")
    return _SHELL


def run(code, store_history=True):
    return shell().run_cell(code, store_history=store_history)


def must_run(code):
    r = run(code)
    if not r.success:
        err = r.error_before_exec or r.error_in_exec
        fail(f"cell {short(code)} failed in the shell while recording: {type(err).__name__}: {err}")
    return r


def sapi(name):
    f = getattr(shell(), name, None)
    if not callable(f):
        fail(f"InteractiveShell has no method {name}() (the task requires it on a running InteractiveShell)")
    return f


def mod():
    try:
        return importlib.import_module("IPython.core.sessionbundle")
    except Exception as e:  # noqa: BLE001
        fail(f"`import IPython.core.sessionbundle` failed: {type(e).__name__}: {e}")


def helper(name):
    f = getattr(mod(), name, None)
    if f is None:
        fail(f"IPython.core.sessionbundle does not define `{name}` (required by the task)")
    return f


def call(desc, f, *a, **kw):
    try:
        return f(*a, **kw)
    except (Violation, CannotEval):
        raise
    except Exception as e:  # noqa: BLE001
        fail(f"{desc} raised {type(e).__name__}: {e}")


def raises(f, *a, **kw):
    """Return the exception f raised, or None."""
    try:
        f(*a, **kw)
    except (Violation, CannotEval):
        raise
    except Exception as e:  # noqa: BLE001
        return e
    return None


def magic(line):
    sh = shell()
    if "session_bundle" not in sh.magics_manager.magics.get("line", {}):
        fail("line magic %session_bundle is not registered on a fresh InteractiveShell "
             "(the task requires `%session_bundle start|status|stop`)")
    return sh.run_line_magic("session_bundle", line)


def mcall(line):
    return call(f"%session_bundle {line}", magic, line)


def api_status():
    return call("session_bundle_status()", sapi("session_bundle_status"))


def has_api(name):
    return callable(getattr(shell(), name, None))


def same_path(a, b):
    try:
        return pathlib.Path(a).expanduser().resolve() == pathlib.Path(b).expanduser().resolve()
    except Exception:  # noqa: BLE001
        return False


def status_problem(st, recording, path):
    if not isinstance(st, dict):
        return f"got {type(st).__name__} {short(st)}, expected a dict {{'recording': bool, 'path': str | None}}"
    if set(st) != {"recording", "path"}:
        return f"got keys {sorted(st)}, expected exactly ['path', 'recording']"
    if st["recording"] is not recording:
        return f"'recording' is {st['recording']!r}, expected {recording}"
    if path is None:
        if st["path"] is not None:
            return f"'path' is {st['path']!r}, expected None"
    elif not isinstance(st["path"], str) or not same_path(st["path"], path):
        return f"'path' is {st['path']!r}, expected the bundle path {str(path)!r} as a str"
    return None


# ------------------------------------------------------------------------------------------------ bundles on disk
TS = "2026-01-02T03:04:05.123456+00:00"
META_KEYS = ["format", "format_version", "created_at", "ipython_version", "python_version", "platform", "redactions"]
EVENT_KEYS = ["type", "seq", "recorded_at", "execution_count", "code", "success", "stdout", "stderr", "execute_result"]


def meta_ok(**kw):
    import IPython

    m = {"format": "ipython-session-bundle", "format_version": 1, "created_at": TS,
         "ipython_version": IPython.__version__, "python_version": platform.python_version(),
         "platform": platform.platform(), "redactions": []}
    m.update(kw)
    return m


def ev(seq, code, **kw):
    e = {"type": "cell", "seq": seq, "recorded_at": TS, "execution_count": seq, "code": code, "success": True,
         "stdout": "", "stderr": "", "execute_result": {}}
    e.update(kw)
    return e


def ev_err(seq, code, ename="ZeroDivisionError", evalue="division by zero"):
    return ev(seq, code, success=False, error={"ename": ename, "evalue": evalue, "traceback": [
        "Traceback (most recent call last):", f'  File "<cell>", line 1, in <module>', f"{ename}: {evalue}"]})


def write_bundle(path, meta, events, members=("metadata.json", "events.jsonl"), events_text=None, meta_text=None):
    path = pathlib.Path(path)
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        if "metadata.json" in members:
            z.writestr("metadata.json", meta_text if meta_text is not None else json.dumps(meta, indent=1))
        if "events.jsonl" in members:
            z.writestr("events.jsonl", events_text if events_text is not None
                       else "".join(json.dumps(e) + "\n" for e in events))
    return path


def read_zip(path, what="the bundle"):
    p = pathlib.Path(path)
    if not p.is_file():
        fail(f"{what} {str(p)!r} does not exist as a file")
    if not zipfile.is_zipfile(p):
        fail(f"{what} {str(p)!r} is not a ZIP archive")
    with zipfile.ZipFile(p) as z:
        names = z.namelist()
        if "metadata.json" not in names or "events.jsonl" not in names:
            fail(f"{what} {str(p)!r} must contain metadata.json and events.jsonl at the archive root; it has {names}")
        meta_raw = z.read("metadata.json").decode("utf-8")
        ev_raw = z.read("events.jsonl").decode("utf-8")
    try:
        meta = json.loads(meta_raw)
    except ValueError as e:
        fail(f"metadata.json in {what} is not valid JSON: {e}")
    events = []
    for i, line in enumerate(ev_raw.splitlines(), 1):
        if not line.strip():
            continue
        try:
            events.append(json.loads(line))
        except ValueError:
            fail(f"events.jsonl line {i} in {what} is not valid JSON: {short(line)}")
    return meta, events, ev_raw


def bundle_file(ret, given):
    """The bundle the shell wrote: the path stop returned if it names a file, else the path we gave."""
    if isinstance(ret, (str, os.PathLike)) and pathlib.Path(ret).is_file():
        return pathlib.Path(ret)
    return pathlib.Path(given)


def is_iso(s):
    if not isinstance(s, str) or len(s) < 10:
        return False
    if s.endswith("Z"):
        s = s[:-1] + "+00:00"
    try:
        datetime.datetime.fromisoformat(s)
        return True
    except ValueError:
        return False


def is_int(x):
    return isinstance(x, int) and not isinstance(x, bool)


def codes(events):
    return [str(e.get("code", "")).strip() if isinstance(e, dict) else None for e in events]


def find(events, code):
    want = code.strip()
    for e in events:
        if isinstance(e, dict) and isinstance(e.get("code"), str) and e["code"].strip() == want:
            return e
    fail(f"no event in events.jsonl has code {short(want)}; recorded codes: {short(codes(events), 300)}")


def user_events(events):
    return [e for e in events if "session_bundle" not in str(e.get("code", "") if isinstance(e, dict) else e)]


def record(path, cells, **kw):
    """Record `cells` with the programmatic API; return (meta, events, raw_events_text, bundle_path)."""
    start, stop = sapi("start_session_bundle"), sapi("stop_session_bundle")
    call(f"start_session_bundle({short(str(path))}{', ' if kw else ''}{', '.join(f'{k}={v!r}' for k, v in kw.items())})",
         start, str(path), **kw)
    for c in cells:
        run(c)
    ret = call("stop_session_bundle()", stop)
    bp = bundle_file(ret, path)
    meta, events, raw = read_zip(bp, "the bundle written by stop_session_bundle()")
    return meta, events, raw, bp


STD = [
    ("set", "std_x = 1"),
    ("print", 'print("hello")'),
    ("expr", "40 + 2"),
    ("mixed", "print('a'); 'b' * 2"),
    ("swrite", "import sys; _ = sys.stdout.write('raw-out')"),
    ("ewrite", "import sys; _ = sys.stderr.write('warn!\\n')"),
    ("zerodiv", "1/0"),
    ("nested", "def std_f():\n    raise ValueError('boom-' + str(std_x))\nstd_f()"),
    ("syntax", "def broken(:\n    pass"),
    ("name", "undefined_name_xyz"),
    ("printerr", "print('before'); 1/0"),
    ("after", "std_y = std_x + 41\nstd_y"),
    ("none", "std_z = None"),
]
STDC = dict(STD)
FAILING = {"zerodiv", "nested", "syntax", "name", "printerr"}


def record_std(name="std"):
    meta, events, raw, bp = record(TMP / f"{name}.ipybundle", [c for _, c in STD])
    return meta, events, raw, bp


def ev_by(events, key):
    return find(events, STDC[key])


def event_schema_problems(e, i, with_error=True):
    p = []
    w = f"event #{i}"
    if not isinstance(e, dict):
        return [f"{w} is not a JSON object"]
    missing = [k for k in EVENT_KEYS if k not in e]
    if missing:
        p.append(f"{w} (code {short(e.get('code'), 60)}) lacks required field(s) {missing}")
    if "type" in e and e["type"] != "cell":
        p.append(f"{w}: type is {e['type']!r}, expected 'cell'")
    if "seq" in e and not is_int(e["seq"]):
        p.append(f"{w}: seq {e['seq']!r} is not an int")
    if "recorded_at" in e and not is_iso(e["recorded_at"]):
        p.append(f"{w}: recorded_at {e['recorded_at']!r} is not an ISO-8601 timestamp")
    if "execution_count" in e and not (e["execution_count"] is None or is_int(e["execution_count"])):
        p.append(f"{w}: execution_count {e['execution_count']!r} is neither an int nor null")
    for k in ("code", "stdout", "stderr"):
        if k in e and not isinstance(e[k], str):
            p.append(f"{w}: {k} is {type(e[k]).__name__}, expected a string")
    if "success" in e and not isinstance(e["success"], bool):
        p.append(f"{w}: success {e['success']!r} is not a boolean")
    if "execute_result" in e:
        er = e["execute_result"]
        if not isinstance(er, dict):
            p.append(f"{w}: execute_result is {type(er).__name__}, expected an object")
        elif er and not isinstance(er.get("text/plain"), str):
            p.append(f"{w}: execute_result is non-empty but has no string 'text/plain': {short(er)}")
    if with_error and e.get("success") is False:
        p.extend(error_problems(e, w))
    return p


def error_problems(e, w):
    err = e.get("error")
    if not isinstance(err, dict):
        return [f"{w} (code {short(e.get('code'), 60)}) has success=false but no 'error' object"]
    p = [f"{w}: error lacks '{k}'" for k in ("ename", "evalue", "traceback") if k not in err]
    tb = err.get("traceback")
    if "traceback" in err and not (isinstance(tb, list) and tb and all(isinstance(x, str) for x in tb)):
        p.append(f"{w} (code {short(e.get('code'), 60)}): error.traceback must be a non-empty list of strings, got {short(tb)}")
    return p


def strings_in(x):
    if isinstance(x, str):
        yield x
    elif isinstance(x, dict):
        for k, v in x.items():
            yield str(k)
            yield from strings_in(v)
    elif isinstance(x, list):
        for v in x:
            yield from strings_in(v)


# ======================================================================================================= probes
# ---- magic --------------------------------------------------------------------------------------------------
def magic_cells_session(name):
    p = TMP / f"{name}.ipybundle"
    r = run(f"%session_bundle start {p}")
    if not r.success:
        err = r.error_before_exec or r.error_in_exec
        fail(f"cell '%session_bundle start {p}' failed: {type(err).__name__}: {err}")
    must_run("mag_a = 1")
    must_run("print(mag_a + 1)")
    must_run("mag_b = mag_a * 10")
    r = run("%session_bundle stop")
    if not r.success:
        err = r.error_before_exec or r.error_in_exec
        fail(f"cell '%session_bundle stop' failed: {type(err).__name__}: {err}")
    return read_zip(p, "the bundle written by '%session_bundle stop'")


def R1():
    meta, events, raw = magic_cells_session("magic_cells")
    got = codes(user_events(events))
    want = ["mag_a = 1", "print(mag_a + 1)", "mag_b = mag_a * 10"]
    if got != want:
        fail("ran cells '%session_bundle start <p>', 'mag_a = 1', 'print(mag_a + 1)', 'mag_b = mag_a * 10', "
             "'%session_bundle stop' with run_cell",
             f"expected the bundle's events (ignoring %session_bundle cells) to have codes {want}; got {got}")


def R2():
    meta, events, raw = magic_cells_session("magic_cells_fmt")
    s = Soft()
    seqs = [e.get("seq") if isinstance(e, dict) else None for e in events]
    s.check(seqs == list(range(1, len(events) + 1)),
            f"recording driven by '%session_bundle start/stop' cells: seq values are {seqs}, expected 1..{len(events)}")
    for i, e in enumerate(events, 1):
        for m in event_schema_problems(e, i):
            s.check(False, "recording driven by %session_bundle cells: " + m)
    s.done()


def R3():
    s = Soft()
    st = mcall("status")
    s.check(status_problem(st, False, None) is None,
            f"%session_bundle status before any recording returned {short(st)}: {status_problem(st, False, None)}")
    p = TMP / "mstatus.ipybundle"
    mcall(f"start {p}")
    st = mcall("status")
    pr = status_problem(st, True, p)
    s.check(pr is None, f"%session_bundle status while recording to {p} returned {short(st)}: {pr}")
    mcall("stop")
    s.done()


def R4():
    p1, p2 = TMP / "twice1.ipybundle", TMP / "twice2.ipybundle"
    mcall(f"start {p1}")
    e = raises(magic, f"start {p2}")
    if e is None:
        fail(f"'%session_bundle start {p2}' while a recording to {p1} is active did not raise (expected an exception)")


def R5():
    p1, p2 = TMP / "keep1.ipybundle", TMP / "keep2.ipybundle"
    mcall(f"start {p1}")
    must_run("keep_a = 1")
    raises(magic, f"start {p2}")
    must_run("keep_b = 2")
    mcall("stop")
    s = Soft()
    s.check(not p2.exists(), f"a refused second '%session_bundle start {p2}' still created {p2}")
    meta, events, raw = read_zip(p1, "the first bundle")
    got = codes(user_events(events))
    s.check(got == ["keep_a = 1", "keep_b = 2"],
            f"after a refused second start, the active recording must continue into {p1.name}: expected codes "
            f"['keep_a = 1', 'keep_b = 2'], got {got}")
    s.done()


def existing_targets(prefix):
    t1 = TMP / f"{prefix}_text.ipybundle"
    t1.write_text("pre-existing file, not a bundle\n")
    t2 = write_bundle(TMP / f"{prefix}_bundle.ipybundle", meta_ok(redactions=["OLDPAT"]),
                      [ev(1, "old_cell_1 = 1"), ev(2, "old_cell_2 = 2"), ev(3, "old_cell_3 = 3")])
    return [("an existing plain file", t1), ("an existing bundle", t2)]


def R6():
    s = Soft()
    for label, t in existing_targets("fe"):
        e = raises(magic, f"start {t}")
        if e is None:
            s.check(False, f"'%session_bundle start {t}' on {label} did not raise; expected FileExistsError")
            raises(magic, "stop")
        else:
            s.check(isinstance(e, FileExistsError),
                    f"'%session_bundle start {t}' on {label} raised {type(e).__name__}: {e}; expected FileExistsError")
    s.done()


def R7():
    s = Soft()
    for label, t in existing_targets("fe7"):
        before = t.read_bytes()
        e = raises(magic, f"start {t}")
        if not isinstance(e, FileExistsError):
            continue  # R6 reports this
        s.check(t.read_bytes() == before, f"a start refused with FileExistsError modified {label} {t.name}")
        if has_api("session_bundle_status"):
            st = api_status()
            s.check(isinstance(st, dict) and st.get("recording") is False,
                    f"after '%session_bundle start' was refused with FileExistsError, session_bundle_status() is "
                    f"{short(st)}; expected no active recording")
        else:
            e2 = raises(magic, f"start {TMP / 'fe7_fresh.ipybundle'}")
            s.check(e2 is None, f"after a start refused with FileExistsError, starting on a fresh path raised "
                                f"{type(e2).__name__}: {e2} (a recording seems to be active)")
            raises(magic, "stop")
    s.done()


def R8():
    s = Soft()
    for label, t in existing_targets("ow"):
        r = raises(magic, f"start {t} --overwrite --redact NEWPAT")
        if r is not None:
            s.check(False, f"'%session_bundle start {t.name} --overwrite --redact NEWPAT' on {label} raised "
                           f"{type(r).__name__}: {r}")
            continue
        must_run("new_cell_1 = 'x'")
        must_run("print('NEWPAT-free output')")
        mcall("stop")
        meta, events, raw = read_zip(t, f"the overwritten bundle ({label})")
        got = codes(user_events(events))
        s.check(got == ["new_cell_1 = 'x'", "print('NEWPAT-free output')".replace("NEWPAT", RED)],
                f"after '--overwrite' on {label}, expected only the new cells in the bundle; got codes {got}")
        seqs = [e.get("seq") for e in events if isinstance(e, dict)]
        s.check(seqs[:1] == [1] and seqs == list(range(1, len(seqs) + 1)),
                f"after '--overwrite' on {label}, seq must restart at 1 and be contiguous; got {seqs}")
        s.check(isinstance(meta, dict) and meta.get("redactions") == ["NEWPAT"],
                f"after '--overwrite --redact NEWPAT' on {label}, metadata redactions is "
                f"{short(meta.get('redactions') if isinstance(meta, dict) else meta)}; expected ['NEWPAT']")
    s.done()


# ---- programmatic API ---------------------------------------------------------------------------------------
def R9():
    start, stop = sapi("start_session_bundle"), sapi("stop_session_bundle")
    s = Soft()
    for given in (TMP / "ret_path.ipybundle", str(TMP / "ret_str.ipybundle")):
        r1 = call(f"start_session_bundle({short(given)})", start, given)
        s.check(isinstance(r1, str) and same_path(r1, given),
                f"start_session_bundle({short(given)}) returned {short(r1)}; expected the bundle path as a str")
        must_run("ret_a = 1")
        r2 = call("stop_session_bundle()", stop)
        s.check(isinstance(r2, str) and same_path(r2, given),
                f"stop_session_bundle() returned {short(r2)}; expected the bundle path {str(given)!r} as a str")
        s.check(pathlib.Path(given).is_file(), f"no bundle file at {str(given)!r} after stop_session_bundle()")
    s.done()


def R10():
    start, stop = sapi("start_session_bundle"), sapi("stop_session_bundle")
    s = Soft()
    st = api_status()
    pr = status_problem(st, False, None)
    s.check(pr is None, f"session_bundle_status() before any recording returned {short(st)}: {pr}")
    p = TMP / "api_status.ipybundle"
    call(f"start_session_bundle({str(p)!r})", start, str(p))
    st = api_status()
    pr = status_problem(st, True, p)
    s.check(pr is None, f"session_bundle_status() while recording to {p} returned {short(st)}: {pr}")
    call("stop_session_bundle()", stop)
    s.done()


def R11():
    s = Soft()
    if has_api("start_session_bundle"):
        p = TMP / "after_stop_api.ipybundle"
        call("start_session_bundle()", sapi("start_session_bundle"), str(p))
        must_run("as_a = 1")
        call("stop_session_bundle()", sapi("stop_session_bundle"))
        st = api_status()
        s.check(status_problem(st, False, None) is None,
                f"session_bundle_status() after stop_session_bundle() returned {short(st)}; expected "
                "{'recording': False, 'path': None}")
    else:
        sapi("start_session_bundle")
    p = TMP / "after_stop_magic.ipybundle"
    mcall(f"start {p}")
    must_run("as_b = 1")
    mcall("stop")
    st = mcall("status")
    s.check(status_problem(st, False, None) is None,
            f"%session_bundle status after '%session_bundle stop' returned {short(st)}; expected "
            "{'recording': False, 'path': None}")
    s.done()


def R12():
    cells = ["rt_a = 1", "rt_b = rt_a + 1", "print(rt_b)", "rt_b * 3"]
    meta, events, raw, bp = record(TMP / "api_rt.ipybundle", cells)
    got = codes(events)
    if got != cells:
        fail(f"start_session_bundle(p); run_cell x4 {cells}; stop_session_bundle()",
             f"expected exactly one event per executed cell, in order, with those codes; got {got}")


def R13():
    s = Soft()
    must_run("pre_cell = 1")
    meta, events, raw, bp = record(TMP / "iso1.ipybundle", ["mid_cell = 2"])
    must_run("post_cell = 3")
    got = codes(read_zip(bp)[1])
    s.check(got == ["mid_cell = 2"], f"cells run before start / after stop must not be recorded: expected codes "
                                     f"['mid_cell = 2'], got {got}")
    meta2, events2, raw2, bp2 = record(TMP / "iso2.ipybundle", ["second_cell = 1", "second_cell + 1"])
    got2 = codes(events2)
    s.check(got2 == ["second_cell = 1", "second_cell + 1"],
            f"a second recording in the same shell must contain only its own cells; got codes {got2}")
    seq2 = [e.get("seq") for e in events2 if isinstance(e, dict)]
    s.check(seq2 == [1, 2], f"a second recording in the same shell must restart seq at 1; got {seq2}")
    s.done()


def R14():
    start, stop = sapi("start_session_bundle"), sapi("stop_session_bundle")
    p1, p2 = TMP / "api_twice1.ipybundle", TMP / "api_twice2.ipybundle"
    call("start_session_bundle(p1)", start, str(p1))
    must_run("tw_a = 1")
    e = raises(start, str(p2))
    s = Soft()
    s.check(e is not None, f"start_session_bundle({p2.name}) while a recording to {p1.name} is active did not raise")
    must_run("tw_b = 2")
    call("stop_session_bundle()", stop)
    s.check(not p2.exists(), f"the refused start_session_bundle({p2.name}) created {p2.name}")
    got = codes(read_zip(p1)[1])
    s.check(got == ["tw_a = 1", "tw_b = 2"], f"after a refused second start the first recording must continue: "
                                             f"expected codes ['tw_a = 1', 'tw_b = 2'] in {p1.name}, got {got}")
    s.done()


def R15():
    start, stop = sapi("start_session_bundle"), sapi("stop_session_bundle")
    s = Soft()
    for label, t in existing_targets("apife"):
        before = t.read_bytes()
        e = raises(start, str(t))
        if e is None:
            s.check(False, f"start_session_bundle({t.name}) on {label} did not raise; expected FileExistsError")
            raises(stop)
            continue
        s.check(isinstance(e, FileExistsError),
                f"start_session_bundle({t.name}) on {label} raised {type(e).__name__}: {e}; expected FileExistsError")
        s.check(t.read_bytes() == before, f"a refused start_session_bundle({t.name}) modified {label}")
        r = raises(start, str(t), overwrite=True)
        if r is not None:
            s.check(False, f"start_session_bundle({t.name}, overwrite=True) on {label} raised {type(r).__name__}: {r}")
            continue
        must_run("ow_new = 7")
        call("stop_session_bundle()", stop)
        meta, events, raw = read_zip(t, f"the overwritten bundle ({label})")
        got = codes(events)
        s.check(got == ["ow_new = 7"], f"overwrite=True on {label} must replace the bundle and start fresh; got codes {got}")
        s.check([ev_.get("seq") for ev_ in events if isinstance(ev_, dict)] == [1],
                f"overwrite=True on {label}: seq must restart at 1")
        s.check(isinstance(meta, dict) and meta.get("redactions") == [],
                f"overwrite=True on {label} without redact: metadata redactions is "
                f"{short(meta.get('redactions') if isinstance(meta, dict) else meta)}, expected [] (fresh bundle)")
    s.done()


def R16():
    meta, events, raw, bp = record(TMP / "empty_rec.ipybundle", [])
    s = Soft()
    s.check(events == [], f"start_session_bundle(p) immediately followed by stop_session_bundle() must give zero "
                          f"events; got {len(events)}: {short(codes(events))}")
    s.check(isinstance(meta, dict) and meta.get("format") == "ipython-session-bundle",
            f"empty recording: metadata.json lacks format='ipython-session-bundle': {short(meta)}")
    s.done()


# ---- helpers ------------------------------------------------------------------------------------------------
def sample_bundle(name, with_count=True):
    events = [ev(1, "lb_a = 1"),
              ev(2, "print(lb_a)", stdout="1\n"),
              ev(3, "lb_a + 1", execute_result={"text/plain": "2"}),
              ev_err(4, "1/0")]
    meta = meta_ok(**({"event_count": 4} if with_count else {}))
    return write_bundle(TMP / f"{name}.ipybundle", meta, events), meta, events


def R17():
    load = helper("load_session_bundle")
    s = Soft()
    p, meta, events = sample_bundle("load1")
    for arg in (p, str(p)):
        res = call(f"load_session_bundle({short(arg)})", load, arg)
        try:
            m, evs = res
            evs = list(evs)
        except Exception:  # noqa: BLE001
            fail(f"load_session_bundle({short(arg)}) returned {short(res)}; expected a (metadata, events) pair")
        s.check(m == meta, f"load_session_bundle(): metadata {short(m)} differs from metadata.json {short(meta)}")
        s.check(evs == events, f"load_session_bundle(): events differ from the events.jsonl lines: got {short(evs, 300)}")
    pe = write_bundle(TMP / "load_empty.ipybundle", meta_ok(), [])
    res = call("load_session_bundle(<bundle with no events>)", load, pe)
    try:
        m, evs = res
        evs = list(evs)
    except Exception:  # noqa: BLE001
        fail(f"load_session_bundle(<empty bundle>) returned {short(res)}; expected a (metadata, events) pair")
    s.check(evs == [], f"load_session_bundle(<bundle with empty events.jsonl>) returned events {short(evs)}; expected []")
    s.done()


def R18():
    load = helper("load_session_bundle")
    sh = shell()
    marker = TMP / "load_marker.txt"
    p = write_bundle(TMP / "noexec.ipybundle", meta_ok(), [
        ev(1, f"import pathlib; pathlib.Path({str(marker)!r}).write_text('executed')"),
        ev(2, "LOAD_MARK = 1")])
    count0 = sh.execution_count
    call("load_session_bundle()", load, p)
    s = Soft()
    s.check(not marker.exists(), "load_session_bundle() executed recorded code (a cell's file side effect happened)")
    s.check("LOAD_MARK" not in sh.user_ns, "load_session_bundle() executed recorded code (LOAD_MARK was defined)")
    s.check(sh.execution_count == count0,
            f"load_session_bundle() changed shell.execution_count from {count0} to {sh.execution_count}")
    s.done()


OK_CELLS = ["rp_log = ['c1']", "rp_log.append('c2'); rp_a = 5", "rp_log.append('c3'); rp_b = rp_a * 3"]
ERR_CELLS = ["rp_log = ['c1']", "rp_log.append('c2')", "rp_log.append('c3'); 1/0", "rp_log.append('c4')"]


def ok_bundle(name):
    return write_bundle(TMP / f"{name}.ipybundle", meta_ok(), [ev(i, c) for i, c in enumerate(OK_CELLS, 1)])


def err_bundle(name):
    evs = [ev(1, ERR_CELLS[0]), ev(2, ERR_CELLS[1]), ev_err(3, ERR_CELLS[2]), ev(4, ERR_CELLS[3])]
    return write_bundle(TMP / f"{name}.ipybundle", meta_ok(), evs)


def clear_ns():
    for k in ("rp_log", "rp_a", "rp_b"):
        shell().user_ns.pop(k, None)


def do_replay(desc, path, **kw):
    """Run replay_session_bundle; exceptions are allowed (the task does not say whether replay raises)."""
    rep = helper("replay_session_bundle")
    sh = shell()
    clear_ns()
    c0 = sh.execution_count
    exc = raises(rep, sh, path, **kw)
    if isinstance(exc, TypeError) and "argument" in str(exc):
        fail(f"{desc}: replay_session_bundle(shell, path, {', '.join(f'{k}={v!r}' for k, v in kw.items())}) "
             f"raised TypeError: {exc}")
    return sh.execution_count - c0, sh.user_ns.get("rp_log"), exc


def R19():
    s = Soft()
    p = ok_bundle("replay_ok")
    for arg in (p, str(p)):
        delta, log, exc = do_replay("replay", arg)
        s.check(exc is None, f"replay_session_bundle(shell, {short(arg)}) on a bundle of 3 succeeding cells raised "
                             f"{type(exc).__name__}: {exc}")
        s.check(log == ["c1", "c2", "c3"] and shell().user_ns.get("rp_b") == 15,
                f"replay_session_bundle(shell, path) must re-execute the 3 recorded cells in order in the shell: "
                f"rp_log={short(log)} (expected ['c1', 'c2', 'c3']), rp_b={short(shell().user_ns.get('rp_b'))} "
                "(expected 15)")
    s.done()


def R20():
    s = Soft()
    p = ok_bundle("replay_sh_true")
    for kw in ({}, {"store_history": True}):
        delta, log, exc = do_replay("replay", p, **kw)
        s.check(delta == 3, f"replay_session_bundle(shell, <3-cell bundle>{''.join(f', {k}={v}' for k, v in kw.items())}) "
                            f"advanced shell.execution_count by {delta}; expected 3 (once per replayed cell)")
    pe = err_bundle("replay_sh_true_err")
    delta, log, exc = do_replay("replay", pe, stop_on_error=False, store_history=True)
    s.check(delta == 4, f"replay_session_bundle(shell, <4-cell bundle, cell 3 raises>, stop_on_error=False, "
                        f"store_history=True) advanced execution_count by {delta}; expected 4")
    s.done()


def R21():
    s = Soft()
    p = ok_bundle("replay_sh_false")
    delta, log, exc = do_replay("replay", p, store_history=False)
    s.check(delta == 0, f"replay_session_bundle(shell, <3-cell bundle>, store_history=False) changed "
                        f"shell.execution_count by {delta}; expected no change")
    s.check(log == ["c1", "c2", "c3"], f"replay with store_history=False must still execute the cells: rp_log={short(log)}")
    pe = err_bundle("replay_sh_false_err")
    delta, log, exc = do_replay("replay", pe, stop_on_error=False, store_history=False)
    s.check(delta == 0, f"replay_session_bundle(shell, <bundle with a failing cell>, stop_on_error=False, "
                        f"store_history=False) changed execution_count by {delta}; expected no change")
    s.check(log == ["c1", "c2", "c3", "c4"],
            f"replay with stop_on_error=False, store_history=False must execute all 4 cells: rp_log={short(log)}")
    s.done()


def R22():
    s = Soft()
    pe = err_bundle("replay_stop")
    for kw in ({}, {"stop_on_error": True}, {"stop_on_error": True, "store_history": False}):
        delta, log, exc = do_replay("replay", pe, **kw)
        s.check(isinstance(log, list) and "c4" not in log and log[:2] == ["c1", "c2"],
                f"replay_session_bundle(shell, <cells 1,2 ok; cell 3 raises; cell 4>{''.join(f', {k}={v}' for k, v in kw.items())}): "
                f"expected cells 1-2 executed and cell 4 not executed (stop at the error); rp_log={short(log)}")
    s.done()


def R23():
    s = Soft()
    pe = err_bundle("replay_continue")
    for kw in ({"stop_on_error": False}, {"stop_on_error": False, "store_history": True}):
        delta, log, exc = do_replay("replay", pe, **kw)
        s.check(log == ["c1", "c2", "c3", "c4"],
                f"replay_session_bundle(shell, <cell 3 raises>{''.join(f', {k}={v}' for k, v in kw.items())}) must "
                f"execute every cell, including those after the failure; rp_log={short(log)}")
    s.done()


def R24():
    s = Soft()
    pe = err_bundle("replay_stop_count")
    for kw, store in (({}, True), ({"store_history": True}, True), ({"store_history": False}, False)):
        delta, log, exc = do_replay("replay", pe, **kw)
        n = len(log) if isinstance(log, list) else 0
        want = n if store else 0
        s.check(delta == want,
                f"replay_session_bundle(shell, <cell 3 of 4 raises>{''.join(f', {k}={v}' for k, v in kw.items())}) "
                f"executed {n} cell(s) (stop_on_error default True) but advanced execution_count by {delta}; expected {want}")
    s.done()


def R25():
    sh = shell()
    cells = ["rt2_x = 20", "rt2_y = rt2_x + 22", "print(rt2_y)"]
    meta, events, raw, bp = record(TMP / "roundtrip.ipybundle", cells)
    for k in ("rt2_x", "rt2_y"):
        sh.user_ns.pop(k, None)
    rep = helper("replay_session_bundle")
    c0 = sh.execution_count
    exc = raises(rep, sh, bp)
    s = Soft()
    s.check(exc is None, f"replay_session_bundle(shell, <recorded bundle>) raised {type(exc).__name__}: {exc}")
    s.check(sh.user_ns.get("rt2_y") == 42, f"recorded {cells}, deleted the variables, replayed the bundle: rt2_y is "
                                           f"{short(sh.user_ns.get('rt2_y'))}, expected 42")
    s.check(sh.execution_count - c0 == 3, f"replaying the recorded 3-cell bundle advanced execution_count by "
                                          f"{sh.execution_count - c0}; expected 3")
    s.done()


def R26():
    save = helper("save_session_bundle")
    s = Soft()
    meta = meta_ok(redactions=["sv"])
    events = [ev(1, "sv_a = 1"), ev(2, "sv_a", execute_result={"text/plain": "1"}), ev_err(3, "1/0")]
    for given, evs in ((str(TMP / "saved_str.ipybundle"), events), (TMP / "saved_path.ipybundle", []),
                       (TMP / "saved_full.ipybundle", events)):
        ret = call(f"save_session_bundle({short(given)}, meta, events)", save, given, meta, evs)
        s.check(isinstance(ret, pathlib.Path) and same_path(ret, given),
                f"save_session_bundle({short(given)}, ...) returned {short(ret)}; expected the bundle path as a pathlib.Path")
        m, got, raw = read_zip(given, "the bundle written by save_session_bundle()")
        s.check(isinstance(m, dict) and all(m.get(k) == v for k, v in meta.items()),
                f"save_session_bundle(): metadata.json {short(m)} does not hold the given metadata {short(meta)}")
        s.check(len(got) == len(evs) and all(isinstance(g, dict) and all(g.get(k) == v for k, v in e.items())
                                             for g, e in zip(got, evs)),
                f"save_session_bundle(): events.jsonl holds {short(got, 300)}; expected the {len(evs)} given events")
    s.done()


def R27():
    save = helper("save_session_bundle")
    s = Soft()
    meta, events = meta_ok(), [ev(1, "x = 1")]
    for label, kw in (("default overwrite", {}), ("overwrite=False", {"overwrite": False})):
        t = TMP / f"save_exists_{len(kw)}.ipybundle"
        t.write_text("keep me\n")
        e = raises(save, t, meta, events, **kw)
        s.check(isinstance(e, FileExistsError),
                f"save_session_bundle(<existing file>, meta, events) with {label} "
                f"{'did not raise' if e is None else f'raised {type(e).__name__}: {e}'}; expected FileExistsError")
        s.check(t.read_text() == "keep me\n", f"save_session_bundle with {label} modified the existing file")
    s.done()


def R28():
    save = helper("save_session_bundle")
    t = write_bundle(TMP / "save_ow.ipybundle", meta_ok(redactions=["old"]), [ev(1, "old = 1"), ev(2, "old2 = 2")])
    meta, events = meta_ok(redactions=["new"]), [ev(1, "fresh = 1")]
    call("save_session_bundle(<existing bundle>, meta, events, overwrite=True)", save, t, meta, events, overwrite=True)
    m, got, raw = read_zip(t, "the bundle replaced by save_session_bundle(..., overwrite=True)")
    if not (isinstance(m, dict) and m.get("redactions") == ["new"] and codes(got) == ["fresh = 1"]):
        fail("save_session_bundle(<existing bundle>, meta, events, overwrite=True) must replace the bundle: "
             f"got redactions {short(m.get('redactions') if isinstance(m, dict) else m)} and codes {codes(got)}; "
             "expected ['new'] and ['fresh = 1']")


def valid_bundles():
    out = []
    p, _, _ = sample_bundle("valid_nocount", with_count=False)
    out.append(("events incl. a failing cell, no event_count", p))
    p, _, _ = sample_bundle("valid_count", with_count=True)
    out.append(("same with event_count=4", p))
    out.append(("no events, event_count=0", write_bundle(TMP / "valid_empty.ipybundle", meta_ok(event_count=0), [])))
    out.append(("no events, no event_count", write_bundle(TMP / "valid_empty2.ipybundle", meta_ok(), [])))
    out.append(("execution_count null, text/plain '' and redactions",
                write_bundle(TMP / "valid_misc.ipybundle", meta_ok(redactions=["a", "b"]),
                             [ev(1, "x", execution_count=None, execute_result={"text/plain": ""}),
                              ev(2, "y = 2", execution_count=None)])))
    return out


def R29():
    val = helper("validate_session_bundle")
    s = Soft()
    for label, p in valid_bundles():
        for kw in ({}, {"strict": True}, {"strict": False}):
            r = raises(val, p, **kw)
            if r is not None:
                s.check(False, f"validate_session_bundle(<valid bundle: {label}>{', strict=' + str(kw['strict']) if kw else ''}) "
                               f"raised {type(r).__name__}: {str(r)[:200]}")
                continue
            res = val(p, **kw)
            s.check(isinstance(res, list) and res == [],
                    f"validate_session_bundle(<valid bundle: {label}>{', strict=' + str(kw['strict']) if kw else ''}) "
                    f"returned {short(res)}; expected []")
    s.done()


def invalid_bundles():
    """(label, path) pairs, each violating exactly one rule stated in the task."""
    cases = []

    def add(label, meta=None, events=None, **kw):
        n = len(cases)
        p = write_bundle(TMP / f"invalid_{n:02d}.ipybundle", meta if meta is not None else meta_ok(),
                         events if events is not None else [ev(1, "a = 1"), ev(2, "a")], **kw)
        cases.append((label, p))

    add("metadata format != 'ipython-session-bundle'", meta_ok(format="something-else"))
    add("metadata format_version = 0", meta_ok(format_version=0))
    add("metadata created_at not ISO-8601", meta_ok(created_at="yesterday"))
    for k in META_KEYS:
        m = meta_ok()
        del m[k]
        add(f"metadata lacks '{k}'", m)
    add("metadata redactions is not a list of strings", meta_ok(redactions="abc"))
    add("metadata event_count=5 with 2 events", meta_ok(event_count=5))
    add("event type 'markdown'", events=[ev(1, "a = 1"), ev(2, "a", type="markdown")])
    add("seq starts at 2", events=[ev(2, "a = 1"), ev(3, "a")])
    add("seq starts at 0", events=[ev(0, "a = 1"), ev(1, "a")])
    add("seq gap 1,3", events=[ev(1, "a = 1"), ev(3, "a")])
    add("seq repeated 1,1", events=[ev(1, "a = 1"), ev(1, "a")])
    for k in EVENT_KEYS:
        e2 = ev(2, "a")
        del e2[k]
        add(f"event lacks '{k}'", events=[ev(1, "a = 1"), e2])
    add("recorded_at not ISO-8601", events=[ev(1, "a = 1"), ev(2, "a", recorded_at="not-a-time")])
    add("execution_count is a string", events=[ev(1, "a = 1"), ev(2, "a", execution_count="2")])
    add("execute_result is not an object", events=[ev(1, "a = 1"), ev(2, "a", execute_result="1")])
    add("execute_result non-empty without text/plain",
        events=[ev(1, "a = 1"), ev(2, "a", execute_result={"text/html": "<b>1</b>"})])
    add("execute_result text/plain not a string", events=[ev(1, "a = 1"), ev(2, "a", execute_result={"text/plain": 1})])
    add("success=false without error", events=[ev(1, "a = 1"), ev(2, "1/0", success=False)])
    bad = ev_err(2, "1/0")
    bad["error"]["traceback"] = []
    add("error traceback is an empty list", events=[ev(1, "a = 1"), bad])
    bad = ev_err(2, "1/0")
    bad["error"]["traceback"] = "Traceback: ZeroDivisionError"
    add("error traceback is a string, not a list", events=[ev(1, "a = 1"), bad])
    bad = ev_err(2, "1/0")
    bad["error"]["traceback"] = [1, 2]
    add("error traceback is not a list of strings", events=[ev(1, "a = 1"), bad])
    for k in ("ename", "evalue"):
        bad = ev_err(2, "1/0")
        del bad["error"][k]
        add(f"error lacks '{k}'", events=[ev(1, "a = 1"), bad])
    add("ZIP without events.jsonl", members=("metadata.json",))
    add("ZIP without metadata.json", members=("events.jsonl",))
    nz = TMP / f"invalid_{len(cases):02d}.ipybundle"
    nz.write_text("this is not a zip archive\n")
    cases.append(("file is not a ZIP archive", nz))
    return cases


def R30():
    val = helper("validate_session_bundle")
    missed, crashed = [], []
    for label, p in invalid_bundles():
        try:
            res = val(str(p), strict=False)
        except Exception as e:  # noqa: BLE001
            crashed.append(f"{label} ({type(e).__name__}: {str(e)[:80]})")
            continue
        if not (isinstance(res, list) and res and all(isinstance(x, str) and x for x in res)):
            missed.append(f"{label} -> {short(res, 80)}")
    lines = []
    if missed:
        lines.append(f"validate_session_bundle(p, strict=False) must return a non-empty list of error strings for "
                     f"each invalid bundle; it did not for {len(missed)} case(s):")
        lines.append("; ".join(missed)[:900])
    if crashed:
        lines.append(f"with strict=False it must return the errors without raising; it raised for {len(crashed)} case(s):")
        lines.append("; ".join(crashed)[:900])
    if lines:
        fail(*lines)


def R31():
    val = helper("validate_session_bundle")
    err_t = helper("SessionBundleValidationError")
    if not (isinstance(err_t, type) and issubclass(err_t, Exception)):
        fail(f"IPython.core.sessionbundle.SessionBundleValidationError is {short(err_t)}; expected an Exception subclass")
    s = Soft()
    checked = 0
    for label, p in invalid_bundles():
        try:
            errs = val(p, strict=False)
        except Exception:  # noqa: BLE001
            continue
        if not (isinstance(errs, list) and errs):
            continue
        checked += 1
        for kw in ({}, {"strict": True}):
            how = "validate_session_bundle(p)" if not kw else "validate_session_bundle(p, strict=True)"
            e = raises(val, p, **kw)
            if not isinstance(e, err_t):
                s.check(False, f"{how} on an invalid bundle ({label}) "
                               f"{'returned without raising' if e is None else f'raised {type(e).__name__}'}; "
                               "expected SessionBundleValidationError")
                continue
            bpath = getattr(e, "bundle_path", "<missing>")
            s.check(isinstance(bpath, pathlib.Path) and same_path(bpath, p),
                    f"{how} ({label}): SessionBundleValidationError.bundle_path is {short(bpath)}; expected Path({str(p)!r})")
            errors = getattr(e, "errors", "<missing>")
            s.check(isinstance(errors, list) and errors == errs,
                    f"{how} ({label}): SessionBundleValidationError.errors is {short(errors)}; expected the list "
                    f"strict=False returns: {short(errs)}")
    if checked == 0:
        fail("validate_session_bundle(p, strict=False) reported no errors for any invalid bundle, so strict mode "
             "could not raise SessionBundleValidationError for them")
    s.done()


def R32():
    val = helper("validate_session_bundle")
    s = Soft()
    m, e, raw, bp = record_std("std_validate")
    m2, e2, raw2, bp2 = record(TMP / "red_validate.ipybundle", ['vtok = "zz-top-secret"', "print(vtok)", "vtok"],
                               redact=["zz-top-secret"])
    m3, e3, raw3, bp3 = record(TMP / "empty_validate.ipybundle", [])
    for label, p in (("a session with output, results and errors", bp), ("a redacted session", bp2),
                     ("an empty recording", bp3)):
        try:
            res = val(p, strict=False)
        except Exception as ex:  # noqa: BLE001
            s.check(False, f"validate_session_bundle(<bundle recorded from {label}>, strict=False) raised "
                           f"{type(ex).__name__}: {ex}")
            continue
        s.check(res == [], f"validate_session_bundle(<bundle recorded by the shell: {label}>) reports errors: {short(res, 400)}")
    s.done()


def R33():
    rec = helper("session_bundle_recorder")
    sh = shell()
    p = TMP / "recorder.ipybundle"
    s = Soft()
    cm = call("session_bundle_recorder(shell, path)", rec, sh, p)
    if not (hasattr(cm, "__enter__") and hasattr(cm, "__exit__")):
        fail(f"session_bundle_recorder(shell, path) returned {short(cm)}, which is not a context manager")
    call("entering session_bundle_recorder(shell, path)", cm.__enter__)
    inside = api_status() if has_api("session_bundle_status") else None
    must_run("rec_a = 1")
    must_run("print(rec_a)")
    call("exiting session_bundle_recorder(shell, path)", cm.__exit__, None, None, None)
    if inside is not None:
        pr = status_problem(inside, True, p)
        s.check(pr is None, f"inside `with session_bundle_recorder(shell, p):` session_bundle_status() is {short(inside)}: {pr}")
        after = api_status()
        s.check(isinstance(after, dict) and after.get("recording") is False,
                f"after the `with session_bundle_recorder(...)` block, session_bundle_status() is {short(after)}; "
                "expected recording False")
    must_run("rec_after = 1")
    got = codes(read_zip(p, "the bundle written by session_bundle_recorder")[1])
    s.check(got == ["rec_a = 1", "print(rec_a)"],
            f"session_bundle_recorder must record exactly the cells run inside the block; got codes {got}")
    s.done()


def R34():
    rec = helper("session_bundle_recorder")
    sh = shell()
    s = Soft()
    tp = TMP / "rec_exists.ipybundle"
    tp.write_text("existing\n")
    t = str(tp)

    def enter_default():
        with rec(sh, t):
            run("rec_never = 1")

    e = raises(enter_default)
    s.check(isinstance(e, FileExistsError),
            f"`with session_bundle_recorder(shell, <existing path>):` "
            f"{'did not raise' if e is None else f'raised {type(e).__name__}: {e}'}; expected FileExistsError")
    s.check(tp.read_bytes() == b"existing\n", "session_bundle_recorder on an existing path without overwrite modified it")
    if e is None and has_api("stop_session_bundle"):
        raises(sapi("stop_session_bundle"))

    def enter_overwrite():
        with rec(sh, t, overwrite=True):
            must_run("rec_ow = 1")

    e = raises(enter_overwrite)
    if e is not None:
        s.check(False, f"`with session_bundle_recorder(shell, <existing path>, overwrite=True):` raised "
                       f"{type(e).__name__}: {e}")
    else:
        got = codes(read_zip(t, "the bundle written by session_bundle_recorder(..., overwrite=True)")[1])
        s.check(got == ["rec_ow = 1"], f"session_bundle_recorder(..., overwrite=True) must replace the bundle; got codes {got}")
    s.done()


def R35():
    rec = helper("session_bundle_recorder")
    sh = shell()
    p = TMP / "rec_redact.ipybundle"
    pats = ["rr-secret-one", "rr-secret-two"]

    def body():
        with rec(sh, str(p), redact=list(pats)):
            must_run('rr = "rr-secret-one"')
            must_run("print(rr, 'rr-secret-two')")

    e = raises(body)
    if e is not None:
        fail(f"`with session_bundle_recorder(shell, p, redact={pats}):` raised {type(e).__name__}: {e}")
    meta, events, raw = read_zip(p, "the bundle written by session_bundle_recorder(..., redact=...)")
    s = Soft()
    s.check(isinstance(meta, dict) and meta.get("redactions") == pats,
            f"session_bundle_recorder(..., redact={pats}): metadata redactions is "
            f"{short(meta.get('redactions') if isinstance(meta, dict) else meta)}; expected {pats}")
    leaked = [x for x in pats if x in raw]
    s.check(not leaked, f"session_bundle_recorder(..., redact={pats}): {leaked} still appear in events.jsonl")
    s.check(any(isinstance(e_, dict) and e_.get("code", "").strip() == f'rr = "{RED}"' for e_ in events),
            f"session_bundle_recorder(..., redact=...): expected code 'rr = \"{RED}\"'; got codes {codes(events)}")
    s.done()


class _ProbeBoom(Exception):
    pass


def R36():
    rec = helper("session_bundle_recorder")
    sh = shell()
    p = TMP / "rec_exc.ipybundle"
    s = Soft()
    propagated = False
    try:
        with rec(sh, str(p)):
            must_run("exc_a = 1")
            raise _ProbeBoom("raised inside the with block")
    except _ProbeBoom:
        propagated = True
    except (Violation, CannotEval):
        raise
    except Exception as e:  # noqa: BLE001
        fail(f"session_bundle_recorder: an exception inside the block surfaced as {type(e).__name__}: {e}")
    s.check(propagated, "session_bundle_recorder swallowed an exception raised inside the `with` block")
    if has_api("session_bundle_status"):
        st = api_status()
        s.check(isinstance(st, dict) and st.get("recording") is False,
                f"after the `with session_bundle_recorder` block exited with an exception, session_bundle_status() is "
                f"{short(st)}; expected recording False")
    got = codes(read_zip(p, "the bundle of a recorder block that raised")[1])
    s.check(got == ["exc_a = 1"], f"recorder block exited by exception: expected the bundle to hold ['exc_a = 1'], got {got}")
    s.done()


# ---- format ------------------------------------------------------------------------------------------------
def R37():
    record(TMP / "zipcheck.ipybundle", ["zc = 1", "zc + 1"])


def R38():
    meta, events, raw, bp = record_std("std_meta")
    s = Soft()
    if not isinstance(meta, dict):
        fail(f"metadata.json is {type(meta).__name__}, expected a JSON object")
    missing = [k for k in META_KEYS if k not in meta]
    s.check(not missing, f"metadata.json lacks required key(s) {missing}; has {sorted(meta)}")
    s.check(meta.get("format") == "ipython-session-bundle", f"metadata format is {meta.get('format')!r}, expected 'ipython-session-bundle'")
    fv = meta.get("format_version")
    s.check(is_int(fv) and fv >= 1, f"metadata format_version is {fv!r}, expected an integer >= 1")
    s.check(is_iso(meta.get("created_at")), f"metadata created_at {meta.get('created_at')!r} is not ISO-8601")
    for k in ("ipython_version", "python_version", "platform"):
        s.check(meta.get(k) not in (None, "", [], {}), f"metadata {k} is {meta.get(k)!r}; expected a value")
    red = meta.get("redactions")
    s.check(isinstance(red, list) and all(isinstance(x, str) for x in red),
            f"metadata redactions is {red!r}; expected a list of strings")
    s.done()


def R39():
    s = Soft()
    meta, *_ = record(TMP / "red_none.ipybundle", ["rn = 1"])
    s.check(isinstance(meta, dict) and meta.get("redactions") == [],
            f"recording without redact: metadata redactions is {short(meta.get('redactions') if isinstance(meta, dict) else meta)}; expected []")
    pats = ["zeta-pat", "alpha-pat", "mid-pat"]
    meta, *_ = record(TMP / "red_order.ipybundle", ["ro = 'zeta-pat alpha-pat'"], redact=list(pats))
    s.check(isinstance(meta, dict) and meta.get("redactions") == pats,
            f"start_session_bundle(p, redact={pats}): metadata redactions is "
            f"{short(meta.get('redactions') if isinstance(meta, dict) else meta)}; expected the same list in the same order")
    p = TMP / "red_magic_order.ipybundle"
    mcall(f"start {p} --redact zz-last --redact aa-first")
    must_run("rm = 1")
    mcall("stop")
    meta = read_zip(p)[0]
    s.check(isinstance(meta, dict) and meta.get("redactions") == ["zz-last", "aa-first"],
            f"'%session_bundle start p --redact zz-last --redact aa-first': metadata redactions is "
            f"{short(meta.get('redactions') if isinstance(meta, dict) else meta)}; expected ['zz-last', 'aa-first']")
    s.done()


def R40():
    s = Soft()
    for label, cells in (("no cells", []), ("1 cell", ["ec = 1"]), ("the 13-cell mixed session", [c for _, c in STD])):
        meta, events, raw, bp = record(TMP / f"evcount_{len(cells)}.ipybundle", cells)
        if isinstance(meta, dict) and "event_count" in meta:
            c = meta["event_count"]
            s.check(is_int(c) and c == len(events),
                    f"recording of {label}: metadata event_count is {c!r} but events.jsonl has {len(events)} events")
    s.done()


def R41():
    meta, events, raw, bp = record_std("std_fields")
    s = Soft()
    for i, e in enumerate(events, 1):
        for m in event_schema_problems(e, i, with_error=False):  # the error object is R48's business
            s.check(False, m)
    s.done()


def R42():
    meta, events, raw, bp = record_std("std_seq")
    s = Soft()
    seqs = [e.get("seq") if isinstance(e, dict) else None for e in events]
    s.check(seqs == list(range(1, len(events) + 1)), f"seq values are {seqs}; expected 1..{len(events)} in file order")
    want = [c.strip() for _, c in STD]
    s.check(codes(events) == want, f"events must be in execution order, one per cell: got codes {short(codes(events), 400)}")
    meta1, ev1, *_ = record(TMP / "seq_single.ipybundle", ["only_cell = 1"])
    s.check([e.get("seq") for e in ev1 if isinstance(e, dict)] == [1], f"single-cell recording: seq values "
                                                                       f"{[e.get('seq') for e in ev1 if isinstance(e, dict)]}; expected [1]")
    s.done()


def R43():
    meta, events, raw, bp = record_std("std_code")
    s = Soft()
    have = codes(events)
    for name, c in STD:
        s.check(c.strip() in have, f"no event has code equal to the executed cell source {short(c)}")
    s.done()


def R44():
    meta, events, raw, bp = record_std("std_result")
    s = Soft()
    for key, want in (("expr", "42"), ("mixed", "'bb'"), ("after", "42")):
        er = ev_by(events, key).get("execute_result")
        s.check(isinstance(er, dict) and er.get("text/plain") == want,
                f"cell {short(STDC[key])}: execute_result is {short(er)}; expected text/plain {want!r}")
    for key in ("set", "print", "swrite", "none"):
        er = ev_by(events, key).get("execute_result")
        s.check(isinstance(er, dict) and (er == {} or er.get("text/plain") == ""),
                f"cell {short(STDC[key])} has no expression result, but execute_result is {short(er)} "
                "(expected {} or text/plain '')")
    s.done()


def R45():
    meta, events, raw, bp = record_std("std_stdout")
    s = Soft()
    for key, want in (("set", ""), ("print", "hello\n"), ("expr", ""), ("mixed", "a\n"), ("swrite", "raw-out"),
                      ("after", ""), ("none", "")):
        got = ev_by(events, key).get("stdout")
        s.check(got == want, f"cell {short(STDC[key])}: stdout is {short(got)}; expected exactly {want!r} "
                             "(only explicit writes to sys.stdout, never the displayed expression result)")
    s.done()


def R46():
    meta, events, raw, bp = record_std("std_stderr")
    s = Soft()
    got = ev_by(events, "ewrite").get("stderr")
    s.check(isinstance(got, str) and "warn!" in got,
            f"cell {short(STDC['ewrite'])}: stderr is {short(got)}; expected it to contain 'warn!'")
    for key in ("set", "print", "expr"):
        got = ev_by(events, key).get("stderr")
        s.check(got == "", f"cell {short(STDC[key])} writes nothing to sys.stderr, but stderr is {short(got)}")
    s.done()


def R47():
    meta, events, raw, bp = record_std("std_success")
    s = Soft()
    for key, _ in STD:
        got = ev_by(events, key).get("success")
        want = key not in FAILING
        s.check(got is want, f"cell {short(STDC[key])}: success is {got!r}; expected {want}")
    s.done()


def R48():
    meta, events, raw, bp = record_std("std_error")
    s = Soft()
    for key, ename, frag in (("zerodiv", "ZeroDivisionError", "division by zero"), ("nested", "ValueError", "boom-1"),
                             ("syntax", "SyntaxError", None), ("name", "NameError", "undefined_name_xyz"),
                             ("printerr", "ZeroDivisionError", "division by zero")):
        e = ev_by(events, key)
        err = e.get("error")
        if not isinstance(err, dict):
            s.check(False, f"failing cell {short(STDC[key])}: no 'error' object in its event (success={e.get('success')!r})")
            continue
        s.check(isinstance(err.get("ename"), str) and ename in err["ename"],
                f"failing cell {short(STDC[key])}: error.ename is {short(err.get('ename'))}; expected {ename!r}")
        if frag:
            s.check(isinstance(err.get("evalue"), str) and frag in err["evalue"],
                    f"failing cell {short(STDC[key])}: error.evalue is {short(err.get('evalue'))}; expected it to contain {frag!r}")
        else:
            s.check("evalue" in err, f"failing cell {short(STDC[key])}: error lacks 'evalue'")
        tb = err.get("traceback")
        s.check(isinstance(tb, list) and len(tb) > 0 and all(isinstance(x, str) for x in tb),
                f"failing cell {short(STDC[key])}: error.traceback is {short(tb)}; expected a NON-EMPTY list of strings")
    s.done()


def R49():
    meta, events, raw, bp = record_std("std_tb_stdout")
    got = ev_by(events, "printerr").get("stdout")
    if got != "before\n":
        fail(f"cell {short(STDC['printerr'])}: stdout is {short(got, 300)}; expected exactly 'before\\n' "
             "(the traceback IPython displays is not an explicit write; it belongs in error.traceback)")


RED_PATS = ["s3cr3tTOKEN", "hunter2"]
RED_CELLS = [
    ("code", 'tok = "s3cr3tTOKEN"'),
    ("stdout", "print(tok + ' and hunter2')"),
    ("result", "tok"),
    ("stderr", "import sys; _ = sys.stderr.write('err:' + tok + '\\n')"),
    ("error", "raise ValueError('pre-' + tok)"),
    ("plain", "clean = 'nothing here'"),
]


def redact_code(c, pats):
    for x in pats:
        c = c.replace(x, RED)
    return c


def leaks(raw, events, pats):
    out = [x for x in pats if x in raw]
    for e in events:
        for st in strings_in(e):
            out.extend(x for x in pats if x in st and x not in out)
    return out


def R50():
    meta, events, raw, bp = record(TMP / "redact_api.ipybundle", [c for _, c in RED_CELLS], redact=list(RED_PATS))
    s = Soft()
    lk = leaks(raw, events, RED_PATS)
    s.check(not lk, f"start_session_bundle(p, redact={RED_PATS}): {lk} still appear in events.jsonl")
    by = {k: find(events, redact_code(c, RED_PATS)) for k, c in RED_CELLS}
    s.check(by["code"].get("code", "").strip() == f'tok = "{RED}"', "code occurrences must become <redacted>")
    s.check(by["stdout"].get("stdout") == f"{RED} and {RED}\n",
            f"stdout of {short(RED_CELLS[1][1])} is {short(by['stdout'].get('stdout'))}; expected '{RED} and {RED}\\n'")
    er = by["result"].get("execute_result")
    s.check(isinstance(er, dict) and er.get("text/plain") == f"'{RED}'",
            f"execute_result of cell 'tok' is {short(er)}; expected text/plain \"'{RED}'\"")
    s.check(f"err:{RED}" in str(by["stderr"].get("stderr")),
            f"stderr of the sys.stderr.write cell is {short(by['stderr'].get('stderr'))}; expected it to contain 'err:{RED}'")
    err = by["error"].get("error") if isinstance(by["error"].get("error"), dict) else {}
    s.check(f"pre-{RED}" in str(err.get("evalue")) and RED in "".join(map(str, err.get("traceback") or [])),
            f"error of {short(RED_CELLS[4][1])}: evalue {short(err.get('evalue'))} / traceback must show 'pre-{RED}'")
    s.done()


def R51():
    p = TMP / "redact_magic.ipybundle"
    r = run(f"%session_bundle start {p} --redact s3cr3tTOKEN --redact hunter2")
    if not r.success:
        err = r.error_before_exec or r.error_in_exec
        fail(f"cell '%session_bundle start {p.name} --redact s3cr3tTOKEN --redact hunter2' failed: {type(err).__name__}: {err}")
    must_run('tok = "s3cr3tTOKEN"')
    must_run("print(tok, 'hunter2')")
    r = run("%session_bundle stop")
    if not r.success:
        err = r.error_before_exec or r.error_in_exec
        fail(f"cell '%session_bundle stop' failed: {type(err).__name__}: {err}")
    meta, events, raw = read_zip(p, "the bundle written by '%session_bundle stop'")
    s = Soft()
    lk = leaks(raw, events, RED_PATS)
    s.check(not lk, f"'%session_bundle start p --redact s3cr3tTOKEN --redact hunter2' run in a cell: {lk} still appear "
                    "in events.jsonl (every recorded event must be redacted)")
    have = codes(events)
    s.check(f'tok = "{RED}"' in have, f"expected an event with code 'tok = \"{RED}\"'; got codes {short(have, 300)}")
    pe = [e for e in events if isinstance(e, dict) and str(e.get("code", "")).strip() == "print(tok, '<redacted>')"]
    s.check(bool(pe) and pe[0].get("stdout") == f"{RED} {RED}\n",
            f"stdout of \"print(tok, 'hunter2')\" must be '{RED} {RED}\\n'; got {short(pe[0].get('stdout') if pe else None)}")
    s.done()


def R52():
    pats = ["p.w+d", "a[1]"]
    cells = ['s1 = "p.w+d"', 's2 = "pxwwd"', 's3 = "a[1]"', 's4 = "a1"']
    meta, events, raw, bp = record(TMP / "redact_literal.ipybundle", cells, redact=list(pats))
    s = Soft()
    lk = leaks(raw, events, pats)
    s.check(not lk, f"redact={pats}: the literal strings {lk} still appear in events.jsonl (patterns are literal, not regex)")
    have = codes(events)
    for c in ('s1 = "<redacted>"', 's2 = "pxwwd"', 's3 = "<redacted>"', 's4 = "a1"'):
        s.check(c in have, f"redact={pats} (literal strings): expected an event with code {c!r}; got codes {have}")
    s.done()


def main():
    global _OUT
    rid = sys.argv[1]
    fn = globals().get(rid)
    if fn is None:
        print(f"probe harness: unknown requirement {rid}")
        return 2
    sys.stdout.flush()
    sys.stderr.flush()
    _OUT = os.fdopen(os.dup(1), "w", buffering=1)
    fd = os.open(str(TMP / "shell_output.log"), os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o644)
    os.dup2(fd, 1)
    os.dup2(fd, 2)
    os.close(fd)
    code, lines = 0, []
    try:
        fn()
    except Violation as v:
        code, lines = 1, list(v.args[0])
    except CannotEval as c:
        code, lines = 2, [f"could not evaluate: {c}"]
    except Exception as e:  # noqa: BLE001
        tb = traceback.extract_tb(e.__traceback__)
        where = f"{pathlib.Path(tb[-1].filename).name}:{tb[-1].lineno}" if tb else "?"
        code, lines = 1, [f"unexpected {type(e).__name__} while exercising the feature: {str(e)[:300]} (at {where})"]
    for ln in lines[:5]:
        _OUT.write(str(ln).replace("\n", "\\n")[:1000] + "\n")
    _OUT.flush()
    try:
        sys.stdout.flush()
        sys.stderr.flush()
    except Exception:  # noqa: BLE001
        pass
    os._exit(code)


if __name__ == "__main__":
    sys.exit(main())
