from guardlib import *

# keywords/types uppercase in the input; names lowercase; literals and quoted names kept as written
src = ("CREATE TABLE orders (id BIGINT NOT NULL DEFAULT 0, label TEXT DEFAULT 'N/A' NULL, "
       "\"MixedCase\" VARCHAR(5) NOT NULL, ts TIMESTAMP, d DATE, flag BOOLEAN, n INTEGER, s STRING, "
       "CONSTRAINT pk PRIMARY KEY (id), UNIQUE (label), FOREIGN KEY (n) REFERENCES other_t(id), CHECK (n > 0)) "
       "PARTITION BY d CLUSTER BY id;\n")
body = ["id bigint not null default 0,", "label text default 'N/A' null,", '"MixedCase" varchar(5) not null,',
        "ts timestamp,", "d date,", "flag boolean,", "n integer,", "s string,", "constraint pk primary key (id),",
        "unique (label),", "foreign key (n) references other_t(id),", "check (n > 0)"]
check_layout(src, "create table orders (", body, ["partition by d", "cluster by id", ";"], "uppercase-input")

# semicolon on its own line at depth 0: two statements in a file, and a following select
src2 = "CREATE TABLE a1 (x INT);\nCREATE TABLE b1 (y TEXT, z INT);\nSELECT 1;\n"
out = fmt(src2)
want = ["create table a1 (", "    x int", ")", ";", "create table b1 (", "    y text,", "    z int", ")", ";",
        "select 1", ";"]
got = out.rstrip("\n").split("\n")
if [header_norm(g) for g in got] != want:
    fail("three statements %r should format as the following lines:" % src2, "\n".join(want), "observed:\n" + out[:500])
sys.exit(0)
