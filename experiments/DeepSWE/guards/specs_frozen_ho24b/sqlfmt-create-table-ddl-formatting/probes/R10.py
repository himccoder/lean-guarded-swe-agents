from guardlib import *

require_import()
try:
    from sqlfmt.ddl import DdlColumn, DdlTableConstraint, DdlTable, parse_ddl_table  # noqa
except Exception as e:
    fail("from sqlfmt.ddl import DdlColumn, DdlTableConstraint, DdlTable, parse_ddl_table failed: %s: %s" % (type(e).__name__, str(e)[:200]))


def mk(f, **kw):
    try:
        return f(**kw)
    except Exception as e:
        fail("%s(%s) raised %s: %s" % (f.__name__, ", ".join("%s=%r" % kv for kv in kw.items()), type(e).__name__, str(e)[:150]))


a = mk(DdlColumn, name="a", type_name="int")
if a.has_inline_constraint is not False:
    fail("DdlColumn(name='a', type_name='int').has_inline_constraint should default to False, got %r" % (a.has_inline_constraint,))
if a != mk(DdlColumn, name="a", type_name="int", has_inline_constraint=False):
    fail("DdlColumn equality is value based: DdlColumn('a','int') should equal DdlColumn('a','int',has_inline_constraint=False)")
b = mk(DdlColumn, name="b", type_name="varchar(10)", has_inline_constraint=True)
if b != mk(DdlColumn, name="b", type_name="varchar(10)", has_inline_constraint=True):
    fail("two DdlColumn objects with equal public fields should compare equal")
for other in (mk(DdlColumn, name="b", type_name="varchar(10)"), mk(DdlColumn, name="c", type_name="varchar(10)", has_inline_constraint=True),
              mk(DdlColumn, name="b", type_name="text", has_inline_constraint=True)):
    if b == other:
        fail("DdlColumn objects that differ in a public field must not compare equal: %r vs %r" % (b, other))
if "<+constraint>" not in str(b):
    fail("str(DdlColumn with has_inline_constraint=True) must contain '<+constraint>', got %r" % str(b))
if "<+constraint>" in str(a):
    fail("str(DdlColumn with has_inline_constraint=False) must not contain '<+constraint>', got %r" % str(a))

k1 = mk(DdlTableConstraint, keyword="primary")
if k1 != mk(DdlTableConstraint, keyword="primary") or k1 == mk(DdlTableConstraint, keyword="unique"):
    fail("DdlTableConstraint equality must be value based on keyword")

t = mk(DdlTable, table_name="t", columns=[a, b])
if list(t.table_constraints) != []:
    fail("DdlTable(...).table_constraints should default to [], got %r" % (t.table_constraints,))
t2 = mk(DdlTable, table_name="t", columns=[a, b], table_constraints=[k1])
if t == t2 or t2 != mk(DdlTable, table_name="t", columns=[a, b], table_constraints=[k1]):
    fail("DdlTable equality must be value based on table_name, columns and table_constraints")
if t2.column_count != 2 or t2.constraint_count != 1 or t.constraint_count != 0:
    fail("DdlTable.column_count / constraint_count should be 2 / 1 for 2 columns and 1 table constraint; got %r / %r"
         % (t2.column_count, t2.constraint_count))


def names(xs):
    return [getattr(x, "name", x) for x in xs]


if names(t2.constrained_columns) != ["b"] or names(t2.unconstrained_columns) != ["a"]:
    fail("DdlTable.constrained_columns should hold the column with has_inline_constraint=True ('b') and "
         "unconstrained_columns the other ('a'); got %r and %r" % (t2.constrained_columns, t2.unconstrained_columns))
sys.exit(0)
