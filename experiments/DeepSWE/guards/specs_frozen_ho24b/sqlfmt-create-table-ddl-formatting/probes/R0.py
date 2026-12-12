from guardlib import *

require_import(is_r0=True)
try:
    from sqlfmt.ddl import DdlColumn, DdlTableConstraint, DdlTable, parse_ddl_table  # noqa
except Exception as e:
    fail("from sqlfmt.ddl import DdlColumn, DdlTableConstraint, DdlTable, parse_ddl_table failed: %s: %s" % (type(e).__name__, str(e)[:200]))

src = "CREATE TABLE t (id INT NOT NULL, name TEXT);\n"
out = fmt(src)
exp = ["create table t (", "    id int not null,", "    name text", ")", ";"]
got = [header_norm(out.split("\n")[0])] + out.rstrip("\n").split("\n")[1:]
if got != exp:
    fail("format_string(%r) should give the DDL layout:" % src, "\n".join(exp), "observed:\n" + out[:400])

from sqlfmt.mode import Mode
q = Mode().dialect.initialize_analyzer(line_length=88).parse_query(src)
try:
    t = parse_ddl_table(q.lines)
except Exception as e:
    fail("parse_ddl_table(parsed lines of %r) raised %s: %s" % (src, type(e).__name__, str(e)[:200]))
if t is None or getattr(t, "table_name", None) != "t" or getattr(t, "column_count", None) != 2:
    fail("parse_ddl_table(parsed lines of %r) should give table_name 't' with 2 columns, got %r" % (src, t))
sys.exit(0)
