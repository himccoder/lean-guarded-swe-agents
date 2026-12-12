from guardlib import *

same = [
    "CREATE TABLE t AS SELECT a, b FROM src WHERE a > 1;\n",
    "CREATE TABLE IF NOT EXISTS t AS SELECT 1 AS a;\n",
    "CREATE TABLE t2 LIKE t1;\n",
    "CREATE TABLE t2 (LIKE t1 INCLUDING ALL);\n",
    "CREATE TABLE t4 AS\nSELECT\n    a,\n    B\nFROM src;\n",
    "CREATE TABLE t5 AS (SELECT INT_COL FROM src);\n",
]
for s in same:
    out = fmt(s)
    if out != s:
        fail("this CREATE TABLE form must pass through unchanged:", "input:    %r" % s, "observed: %r" % out)

mixed = "CREATE TABLE a AS SELECT 1;\nCREATE TABLE b (x INT, y TEXT);\nCREATE TABLE c LIKE a;\n"
out = fmt(mixed)
lines = out.rstrip("\n").split("\n")
want = ["CREATE TABLE a AS SELECT 1;", "create table b (", "    x int,", "    y text", ")", ";", "CREATE TABLE c LIKE a;"]
if [header_norm(l) for l in lines] != want:
    fail("CTAS and LIKE statements must pass through unchanged while the plain CREATE TABLE between them is formatted:",
         "input: %r" % mixed, "expected lines: %r" % want, "observed: %r" % lines)
sys.exit(0)
