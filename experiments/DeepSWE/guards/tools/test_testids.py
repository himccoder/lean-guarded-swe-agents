"""Checks that mswea_guard.py's copy of the test-ID normalization equals guards/tools/testids.py, and its behavior on
the IDs that caused false alarms on ho24. Run: .venv-pier/bin/python -I experiments/DeepSWE/guards/tools/test_testids.py
(no mini-swe-agent needed: the copied block is extracted from mswea_guard.py's source and exec'd on its own)."""

import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import testids  # noqa: E402

src = (HERE.parents[1] / "mswea_guard.py").read_text()
start = src.index("_ID_SUBS = [")
end = src.index("def eff_kind(")
ns: dict = {}
exec("import fnmatch, re\n" + src[start:end], ns)

CASES = [
    'test/fetch/cache/response/ResponseCache.test.ts::ResponseCache add() Adds response to cache with "Expires" header '
    'set to "Wed, 09 Dec 2026 12:21:00 GMT".',
    "github.com/tetratelabs/wazero/api::TestEncodeDecodeExternRef/c0001db880",
    "pkg::TestFoo/2026-12-09T10:00:00Z", "a::b (12ms)", "tests/test_x.py::test_seed_1733712345",
    "plain::test_name_v2", "x::0xc000123abc", "x::id 123e4567-e89b-12d3-a456-426614174000",
    "github.com/prometheus/prometheus/promql::TestSortByLabel", "tests/test_cli.py::test_cache[3]",
]
for c in CASES:
    assert ns["norm_test_id"](c) == testids.norm_test_id(c), c
# the two ho24 ID-instability false alarms disappear
base = [CASES[0], CASES[1], "keep::me"]
now = [CASES[0].replace("Wed, 09 Dec 2026 12:21:00", "Thu, 10 Dec 2026 08:01:13"),
       "github.com/tetratelabs/wazero/api::TestEncodeDecodeExternRef/c0002ab990", "keep::me"]
assert testids.lost_tests(base, now) == ([], []) == ns["lost_tests"](base, now)
# a real loss stays a loss; a declared expected change is set apart
assert testids.lost_tests(["a::x Does nothing.", "a::y", "a::z"], ["a::z"], ["*Does nothing*"]) == (["a::y"], ["a::x Does nothing."])
assert ns["lost_tests"](["a::x Does nothing.", "a::y", "a::z"], ["a::z"], ["*Does nothing*"]) == (["a::y"], ["a::x Does nothing."])
# ordinary IDs are unchanged
for c in ("plain::test_name_v2", "github.com/prometheus/prometheus/promql::TestSortByLabel", "tests/test_cli.py::test_cache[3]"):
    assert testids.norm_test_id(c) == c, c
print("TESTIDS OK")
