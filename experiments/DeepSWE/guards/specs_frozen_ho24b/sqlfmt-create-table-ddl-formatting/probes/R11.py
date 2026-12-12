from guardlib import *

require_import()
try:
    from sqlfmt.ddl import DdlColumn, DdlTable, parse_ddl_table
except Exception as e:
    skip("sqlfmt.ddl not importable (R0 reports it): %s" % e)
from sqlfmt.mode import Mode
from sqlfmt.query_formatter import QueryFormatter

COLS = [
    ("id", "int", True), ("name", "varchar(10)", True), ("price", "numeric(10, 2)", False),
    ("tags", "array<string>", False), ("meta", "struct<a int64, b string>", True), ("ref_id", "int", True),
    ("age", "int", True), ("qty", "int", True), ("flag", "boolean", False),
]
ONE = ("CREATE TABLE t (id INT NOT NULL, name VARCHAR(10) DEFAULT 'x', price NUMERIC(10, 2), tags ARRAY<STRING>, "
       "meta STRUCT<a INT64, b STRING> NULL, ref_id INT REFERENCES o(id), age INT CHECK (age > 0), "
       "qty INT CONSTRAINT q CHECK (qty > 0), flag BOOLEAN);")
MULTI = ("CREATE TABLE t (\n  id INT NOT NULL,\n  name VARCHAR(10) DEFAULT 'x',\n  price NUMERIC(10, 2),\n  tags ARRAY<STRING>,\n"
         "  meta STRUCT<a INT64, b STRING> NULL,\n    ref_id INT REFERENCES o(id),\n  age INT CHECK (age > 0),\n"
         "  qty INT\n    CONSTRAINT q CHECK (qty > 0),\n  flag BOOLEAN\n);")
VARIANTS = [
    ("one-line", ONE + "\n", "t"),
    ("multi-line-messy", MULTI + "\n", "t"),
    ("if-not-exists-dotted", ONE.replace("TABLE t", "TABLE IF NOT EXISTS ds.t") + "\n", "ds.t"),
]


def reps(src):
    an = Mode().dialect.initialize_analyzer(line_length=88)
    raw = an.parse_query(src)
    yield "raw-parsed-lines", raw.lines, True
    fm = QueryFormatter(Mode()).format(an.parse_query(src))
    yield "formatter-output-lines", fm.lines, False
    from sqlfmt.api import format_string
    an2 = Mode().dialect.initialize_analyzer(line_length=88)
    yield "relexed-formatted-text", an2.parse_query(format_string(src, Mode())).lines, False


for label, src, tname in VARIANTS:
    for rl, lines, is_raw in reps(src):
        ctx = "variant %s, %s" % (label, rl)
        try:
            tb = parse_ddl_table(lines)
        except Exception as e:
            fail("parse_ddl_table raised %s: %s" % (type(e).__name__, str(e)[:150]), ctx)
        if tb is None:
            fail("parse_ddl_table returned None for a CREATE TABLE query", ctx)
        if squash(tb.table_name) != tname:
            fail("table_name should be %r, got %r" % (tname, tb.table_name), ctx)
        if len(tb.columns) != len(COLS) or tb.column_count != len(COLS):
            fail("expected %d columns %s, got %d: %s" % (len(COLS), [c[0] for c in COLS], len(tb.columns),
                                                        [getattr(c, "name", c) for c in tb.columns]), ctx)
        for col, (n, ty, fl) in zip(tb.columns, COLS):
            tyok = col.type_name == ty if (is_raw or "<" not in ty) else squash(col.type_name) == squash(ty)
            if col.name != n or not tyok or col.has_inline_constraint is not fl:
                fail("column %r: expected type_name %r, has_inline_constraint %r; got type_name %r, has_inline_constraint %r"
                     % (n, ty, fl, col.name and col.type_name, col.has_inline_constraint), ctx)
        if is_raw and tb.columns[0] != DdlColumn(name="id", type_name="int", has_inline_constraint=True):
            fail("parsed DdlColumn should equal DdlColumn('id', 'int', True) (equality on public fields)", ctx)
sys.exit(0)
