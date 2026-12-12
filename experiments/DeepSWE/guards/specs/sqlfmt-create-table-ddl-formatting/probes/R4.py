from guardlib import *

body = ["a int,", "b int,", "c int,", "primary key (a, b),", "foreign key (c) references other_t(id),",
        "unique (b, c),", "check (a > 0),", "constraint ck_b check (b > 0),", "constraint uq_c unique (c),",
        "constraint pk_x primary key (a),", "constraint fk_c foreign key (c) references other_t(id)"]
src = ("CREATE TABLE t (a INT, b INT, c INT, PRIMARY KEY(a, b), FOREIGN KEY(c) REFERENCES other_t(id), UNIQUE(b, c), "
       "CHECK(a > 0), CONSTRAINT ck_b CHECK(b > 0), CONSTRAINT uq_c UNIQUE(c), CONSTRAINT pk_x PRIMARY KEY(a), "
       "CONSTRAINT fk_c FOREIGN KEY(c) REFERENCES other_t(id));\n")
check_layout(src, "create table t (", body, [";"], "one-line-input-no-space-before-paren")
src2 = ("create table t (\n a int,\n b int,\n c int,\n primary key(a, b),\n foreign key(c) references other_t(id),\n"
        " unique(b, c),\n check(a > 0),\n constraint ck_b check(b > 0),\n constraint uq_c unique(c),\n"
        " constraint pk_x primary key(a),\n constraint fk_c foreign key(c) references other_t(id)\n);\n")
check_layout(src2, "create table t (", body, [";"], "multiline-input")
src3 = "create table t (a int not null, b int default 0, primary key(a), check(b >= 0)) partition by a;\n"
check_layout(src3, "create table t (",
             ["a int not null,", "b int default 0,", "primary key (a),", "check (b >= 0)"],
             ["partition by a", ";"], "with-inline-constraints-and-post-body")
sys.exit(0)
