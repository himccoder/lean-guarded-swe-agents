from lib import *

mk()
r = bandit(["-r", SRC, "-f", "json"])
if r.data is None:
    fail("`bandit -r SRC -f json` (no cache options) produced no JSON: rc=%s %s" % (r.rc, r.err[-200:]))
if r.rc != 1:
    fail("`bandit -r SRC -f json` over files with findings: expected exit 1, got %s" % r.rc)
for k in ("results", "errors", "metrics", "generated_at"):
    if k not in r.data:
        fail("JSON output without cache options lost the existing key %r" % k)
if len(r.data["results"]) < 2 or "_totals" not in r.data["metrics"] or "loc" not in r.data["metrics"]["_totals"]:
    fail("JSON output without cache options changed: results=%d, metrics keys=%s" % (len(r.data["results"]), list(r.data["metrics"])[:5]))
r2 = bandit(["-r", OTHER, "-f", "json"])
if r2.rc != 0 or r2.data is None or r2.data.get("results") != []:
    fail("`bandit -r OTHER -f json` over a clean file: expected exit 0 and empty results, got rc=%s" % r2.rc)
r3 = bandit(["-r", SRC, "-f", "txt", "--exit-zero"])
if r3.rc != 0 or "B602" not in r3.out:
    fail("txt output without cache options: expected exit 0 (--exit-zero) and B602 listed, got rc=%s" % r3.rc)
print("ok")
