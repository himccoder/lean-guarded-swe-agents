from guardlib import *

cases = [
    ("a-plain",
     "CREATE TABLE t (id INT NOT NULL, name VARCHAR(10), PRIMARY KEY (id));\n",
     "create table t (",
     ["id int not null,", "name varchar(10),", "primary key (id)"],
     [";"]),
    ("b-compact-no-space-before-paren",
     "create table t(id int,name text);\n",
     "create table t (",
     ["id int,", "name text"],
     [";"]),
    ("c-messy-multiline-input",
     "create table films (code char(5) constraint firstkey primary key,\n  title varchar(40) not null,\n\n"
     "   did integer not null,\n        kind varchar(10)\n)\n;\n".replace("\n\n", "\n"),
     "create table films (",
     ["code char(5) constraint firstkey primary key,", "title varchar(40) not null,",
      "did integer not null,", "kind varchar(10)"],
     [";"]),
    ("d-with-post-body-clauses",
     "create table t (a int, b int, unique (a, b)) partition by a cluster by b;\n",
     "create table t (",
     ["a int,", "b int,", "unique (a, b)"],
     ["partition by a", "cluster by b", ";"]),
    ("e-single-column",
     "CREATE TABLE solo (only_col INT);\n",
     "create table solo (",
     ["only_col int"],
     [";"]),
]
for label, src, header, body, tail in cases:
    check_layout(src, header, body, tail, label)
sys.exit(0)
