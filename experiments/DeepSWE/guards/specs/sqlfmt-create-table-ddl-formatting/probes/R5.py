from guardlib import *

cases = [
    ("all-three-one-line",
     'CREATE TABLE t (a INT, ts TIMESTAMP) PARTITION BY date(ts) CLUSTER BY a, ts OPTIONS(description="Hello");\n',
     "create table t (", ["a int,", "ts timestamp"],
     ["partition by date(ts)", "cluster by a, ts", 'options(description="Hello")', ";"]),
    ("all-three-multiline-input",
     'create table t (a int, ts timestamp)\nPARTITION BY date(ts)\nCLUSTER BY a\nOPTIONS(description="Hello")\n;\n',
     "create table t (", ["a int,", "ts timestamp"],
     ["partition by date(ts)", "cluster by a", 'options(description="Hello")', ";"]),
    ("options-only",
     'create table t (a int) OPTIONS(description="x");\n',
     "create table t (", ["a int"], ['options(description="x")', ";"]),
    ("cluster-only-with-table-constraint",
     "create table t (a int, b int, primary key(a)) CLUSTER BY a, b;\n",
     "create table t (", ["a int,", "b int,", "primary key (a)"], ["cluster by a, b", ";"]),
    ("partition-only-nested-type-column",
     "create table t (a int, tags ARRAY<STRING>) PARTITION BY a;\n",
     "create table t (", ["a int,", "tags array<string>"], ["partition by a", ";"]),
]
for label, src, header, body, tail in cases:
    check_layout(src, header, body, tail, label)
sys.exit(0)
