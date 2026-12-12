from guardlib import *

require_import()
try:
    from sqlfmt.ddl import DdlTable, parse_ddl_table
except Exception as e:
    skip("sqlfmt.ddl not importable (R0 reports it): %s" % e)
from sqlfmt.mode import Mode
from sqlfmt.query_formatter import QueryFormatter
from sqlfmt.api import format_string

SRC = ("CREATE TABLE t (a INT NOT NULL, b INT, c INT, PRIMARY KEY (a, b), FOREIGN KEY (c) REFERENCES other_t(id), "
       "UNIQUE (b, c), CHECK (a > 0), CONSTRAINT ck_b CHECK (b > 0), CONSTRAINT uq_c UNIQUE (c), "
       "CONSTRAINT pk_x PRIMARY KEY (a), CONSTRAINT fk_c FOREIGN KEY (c) REFERENCES other_t(id));\n")
MULTI = ("create table t (\na int not null,\nb int,\nc int,\nprimary key (a, b),\nforeign key (c) references other_t(id),\n"
         "unique (b, c),\ncheck (a > 0),\nconstraint ck_b check (b > 0),\nconstraint uq_c unique (c),\n"
         "constraint pk_x primary key (a),\nconstraint fk_c foreign key (c) references other_t(id)\n);\n")


def tables(src):
    an = Mode().dialect.initialize_analyzer(line_length=88)
    yield "raw", an.parse_query(src).lines
    yield "formatter-output", QueryFormatter(Mode()).format(an.parse_query(src)).lines
    yield "relexed-formatted", Mode().dialect.initialize_analyzer(line_length=88).parse_query(format_string(src, Mode())).lines


results = []
for variant, src in (("one-line", SRC), ("multi-line", MULTI)):
    for rl, lines in tables(src):
        ctx = "%s input, %s" % (variant, rl)
        try:
            tb = parse_ddl_table(lines)
        except Exception as e:
            fail("parse_ddl_table raised %s: %s" % (type(e).__name__, str(e)[:150]), ctx)
        if tb is None:
            fail("parse_ddl_table returned None for a CREATE TABLE query", ctx)
        if tb.column_count != 3 or [c.name for c in tb.columns] != ["a", "b", "c"]:
            fail("expected exactly the 3 columns a, b, c (table-level constraints are not columns); got %r"
                 % [c.name for c in tb.columns], ctx)
        if tb.constraint_count != 8 or len(tb.table_constraints) != 8:
            fail("expected 8 table-level constraints (primary key, foreign key, unique, bare check, and 4 named "
                 "CONSTRAINT forms); got constraint_count=%r" % (tb.constraint_count,), ctx)
        for k in tb.table_constraints:
            if not isinstance(k.keyword, str) or not k.keyword or k.keyword != k.keyword.lower():
                fail("DdlTableConstraint.keyword must be a non-empty lowercase str; got %r" % (k.keyword,), ctx)
        if [getattr(c, "name", c) for c in tb.constrained_columns] != ["a"]:
            fail("constrained_columns should be only column a (the only one with an inline NOT NULL); got %r"
                 % (tb.constrained_columns,), ctx)
        results.append((ctx, tb))
first = results[0][1]
for ctx, tb in results[1:]:
    if tb != first:
        fail("parse_ddl_table gave different tables for the same CREATE TABLE in different parsed representations:",
             results[0][0] + ": " + str(first)[:150], ctx + ": " + str(tb)[:150])

an = Mode().dialect.initialize_analyzer(line_length=88)
for s in ("SELECT 1 AS a FROM t;\n", "DROP TABLE t;\n", "CREATE VIEW v AS SELECT 1;\n", "INSERT INTO t VALUES (1);\n"):
    for lines in (an.parse_query(s).lines, QueryFormatter(Mode()).format(an.parse_query(s)).lines):
        try:
            r = parse_ddl_table(lines)
        except Exception as e:
            fail("parse_ddl_table raised %s on non-CREATE TABLE input %r; it must return None" % (type(e).__name__, s))
        if r is not None:
            fail("parse_ddl_table must return None when the query is not a CREATE TABLE; got %r for %r" % (r, s))
sys.exit(0)
