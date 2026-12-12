"""Stable test IDs for the regression check (gate v2, 2026-12-09).

Some test IDs contain values that change from run to run: a date or time (happy-dom's ResponseCache test names embed
today's date), a pointer address (Go subtests named after `%p`, e.g. TestEncodeDecodeExternRef/c0001db880), a
duration or a long random number. Comparing raw IDs reports such tests as "no longer passing" when they only got a
new name. `norm_test_id` replaces those parts with placeholders; the regression check compares normalized IDs.

mswea_guard.py carries an identical copy of `norm_test_id` (it is installed into the task container as one module);
test_guard_unit.py checks that the two agree.
"""

import fnmatch
import re

_SUBS = [
    # RFC 1123 / HTTP dates: "Wed, 09 Dec 2026 12:21:00 GMT"
    (re.compile(r"\b(?:Mon|Tue|Wed|Thu|Fri|Sat|Sun),? \d{1,2} [A-Z][a-z]{2} \d{4} \d{2}:\d{2}:\d{2}(?: ?(?:GMT|UTC|[+-]\d{4}))?"), "<date>"),
    # ISO dates and timestamps: 2026-12-09, 2026-12-09T12:21:00.123Z
    (re.compile(r"\b\d{4}-\d{2}-\d{2}(?:[T ]\d{2}:\d{2}(?::\d{2}(?:\.\d+)?)?(?:Z|[+-]\d{2}:?\d{2})?)?"), "<date>"),
    (re.compile(r"\b\d{1,2}:\d{2}:\d{2}(?:\.\d+)?\b"), "<time>"),
    # addresses: 0xc000123abc, and Go %p without the 0x prefix (c000 followed by 6+ hex digits)
    (re.compile(r"0x[0-9a-fA-F]{4,}"), "<addr>"),
    (re.compile(r"\bc0[0-9a-f]{6,}\b"), "<addr>"),
    # UUIDs and long hex strings with at least one digit
    (re.compile(r"\b[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\b"), "<uuid>"),
    # durations in test names: (12ms), 0.53s, 1.2 s
    (re.compile(r"\(?\b\d+(?:\.\d+)? ?(?:ns|us|µs|ms|s)\b\)?"), "<dur>"),
    # long numbers (timestamps, ports, pids, seeds)
    (re.compile(r"\d{6,}"), "<num>"),
]


def norm_test_id(t: str) -> str:
    t = t.strip()
    for rx, rep in _SUBS:
        t = rx.sub(rep, t)
    return t


def lost_tests(base_ids, now_ids, expected_changes=()) -> tuple[list[str], list[str]]:
    """(blocking, expected): base-passing tests that no longer pass, compared on normalized IDs. A lost test that
    matches one of `expected_changes` (fnmatch globs on the raw or normalized ID, or plain substrings) is put in
    `expected`: the spec writer declared, from the task text, that the task changes the behavior it checks."""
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
