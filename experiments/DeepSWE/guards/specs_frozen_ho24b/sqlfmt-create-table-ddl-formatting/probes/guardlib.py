import os
import re
import sys


def fail(*lines):
    print("\n".join(str(x) for x in lines[:5]))
    sys.exit(1)


def skip(msg):
    print("could not evaluate: " + str(msg)[:400])
    sys.exit(2)


def import_status():
    shared = os.environ.get("GUARD_SHARED", "")
    try:
        status = open(os.path.join(shared, "import_status")).read().strip()
    except OSError:
        return "ok", ""
    err = ""
    if status != "ok":
        try:
            err = open(os.path.join(shared, "import_err")).read().strip()
        except OSError:
            pass
    return status, err


def require_import(is_r0=False):
    """R0 reports a broken package as a violation; others report 'no info'."""
    status, err = import_status()
    if status != "ok":
        tail = " | ".join(err.splitlines()[-3:])
        if is_r0:
            fail("package sqlfmt no longer imports after the change: " + tail[:400])
        skip("sqlfmt does not import (reported by R0): " + tail[:300])
    from sqlfmt.api import format_string
    from sqlfmt.mode import Mode

    return format_string, Mode


_fs = None


def fmt(src, line_length=88):
    global _fs
    format_string, Mode = require_import()
    try:
        return format_string(src, Mode(line_length=line_length))
    except Exception as e:  # noqa
        fail(
            "format_string raised %s: %s" % (type(e).__name__, str(e)[:150]),
            "input: %r" % src[:300],
        )


def squash(s):
    return re.sub(r"\s+", "", s)


def header_norm(line):
    # 'create table t(' and 'create table t (' are both acceptable
    return re.sub(
        r"^(create table (?:if not exists )?\S+?) ?\($", r"\1 (", line
    )


def line_eq(actual, expected):
    """exact, except lines holding <> types or options(...) args, which are
    compared ignoring whitespace (spacing there is not pinned by the text)."""
    if "<" in expected or expected.startswith("options") or "=" in expected:
        return squash(actual) == squash(expected)
    return actual == expected


def check_layout(src, header, body, tail, label="", line_length=88):
    """Format src and compare to: header line, indented body lines, depth-0
    tail lines (the `)` line is implied between body and tail)."""
    out = fmt(src, line_length)
    lines = out.rstrip("\n").split("\n")
    want_n = 1 + len(body) + 1 + len(tail)
    exp_all = [header] + ["    " + b for b in body] + [")"] + tail
    ctx = "case %s: input %r" % (label, src[:200])

    def bad(msg):
        fail(
            msg,
            ctx,
            "expected (indent of body lines >0):",
            "\n".join(exp_all)[:600],
            "observed:\n" + out[:600],
        )

    if len(lines) != want_n:
        bad("expected %d output lines, observed %d" % (want_n, len(lines)))
    if header_norm(lines[0]) != header:
        bad("first line is %r, expected %r" % (lines[0], header))
    indents = set()
    for i, b in enumerate(body, start=1):
        a = lines[i]
        ind = len(a) - len(a.lstrip(" "))
        indents.add(ind)
        if ind == 0:
            bad("line %d must be indented: %r" % (i + 1, a))
        if not line_eq(a.strip(), b):
            bad("line %d is %r, expected %r" % (i + 1, a.strip(), b))
    if len(indents) > 1:
        bad("body lines have different indentation")
    if lines[1 + len(body)] != ")":
        bad("closing line is %r, expected ')' alone at depth 0" % lines[1 + len(body)])
    for j, t in enumerate(tail):
        a = lines[2 + len(body) + j]
        if a != a.lstrip() or not line_eq(a, t):
            bad("line %d is %r, expected %r at depth 0" % (3 + len(body) + j, a, t))
    return out
