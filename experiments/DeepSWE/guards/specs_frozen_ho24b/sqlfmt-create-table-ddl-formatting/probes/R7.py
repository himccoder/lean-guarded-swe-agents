from guardlib import *

cases = [
    ("plain",
     "CREATE TABLE IF NOT EXISTS t (id INT NOT NULL, name TEXT);\n",
     "create table if not exists t (", ["id int not null,", "name text"], [";"]),
    ("dotted-name-no-space-before-paren",
     "create table if not exists ds.events(id int, tags ARRAY<STRING>, amount NUMERIC(10,2));\n",
     "create table if not exists ds.events (", ["id int,", "tags array<string>,", "amount numeric(10, 2)"], [";"]),
    ("with-constraints-and-post-body",
     'CREATE TABLE IF NOT EXISTS t (a INT CHECK(a > 0), b INT, PRIMARY KEY(a), CONSTRAINT ck CHECK(b > 0)) '
     'PARTITION BY a CLUSTER BY b OPTIONS(description="x");\n',
     "create table if not exists t (", ["a int check (a > 0),", "b int,", "primary key (a),", "constraint ck check (b > 0)"],
     ["partition by a", "cluster by b", 'options(description="x")', ";"]),
    ("lowercase-multiline-input",
     "create table if not exists t (\n  a int,\n  b int\n)\n;\n",
     "create table if not exists t (", ["a int,", "b int"], [";"]),
]
for label, src, header, body, tail in cases:
    check_layout(src, header, body, tail, label)
sys.exit(0)
