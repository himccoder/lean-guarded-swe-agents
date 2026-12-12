from guardlib import *

cases = [
    ("nested-types",
     "CREATE TABLE t (a ARRAY<STRING>, b STRUCT<x INT64, y STRING>, "
     "c ARRAY<STRUCT<p INT64, q ARRAY<STRING>>>, d NUMERIC(10,2) NOT NULL, e VARCHAR(10));\n",
     "create table t (",
     ["a array<string>,", "b struct<x int64, y string>,",
      "c array<struct<p int64, q array<string>>>,", "d numeric(10, 2) not null,", "e varchar(10)"],
     [";"]),
    ("function-and-references-brackets",
     "CREATE TABLE t (g INT, h INT, e INT DEFAULT greatest(1,2) NOT NULL, f INT REFERENCES other_t(a), "
     "FOREIGN KEY (g, h) REFERENCES other_t(g,h));\n",
     "create table t (",
     ["g int,", "h int,", "e int default greatest(1, 2) not null,", "f int references other_t(a),",
      "foreign key (g, h) references other_t(g, h)"],
     [";"]),
    ("nested-types-multiline-input",
     "create table t (\n  a struct<x int64,\n  y string>,\n  b numeric(38,9)\n);\n",
     "create table t (",
     ["a struct<x int64, y string>,", "b numeric(38, 9)"],
     [";"]),
]
for label, src, header, body, tail in cases:
    check_layout(src, header, body, tail, label)
sys.exit(0)
