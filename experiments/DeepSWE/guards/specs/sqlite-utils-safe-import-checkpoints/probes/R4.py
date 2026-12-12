from lib import *
try:
    path, db = newdb()
    db.execute("create table t (id integer primary key, age integer)")
    db.execute("insert into t values (1, 10)"); db.execute("insert into t values (2, 20)"); db.conn.commit()
    add = api(db, "add_import_invariant")
    i1 = add("t", "age >= 0")                       # non-aggregate expression
    i2 = add("t", "COUNT(*) >= 2")                  # aggregate expression
    i3 = add("t", "SELECT SUM(age) < 1000")         # select form
    ids = [i1, i2, i3]
    if len(set(map(str, ids))) != 3:
        fail("add_import_invariant should return distinct ids; got %r" % (ids,))
    lst = api(db, "list_import_invariants")("t")
    got = {str(d["id"]): d["expression"] for d in lst}
    if set(got) != set(map(str, ids)) or got[str(i1)].strip() != "age >= 0":
        fail("list_import_invariants('t') should return [{id, expression}] for the 3 added invariants; observed %r" % (lst,))
    v = api(db, "validate_import_invariants")("t")
    if v.get("valid") is not True or list(v.get("failures", [None])) != []:
        fail("validate_import_invariants('t') with all invariants satisfied should return valid=True, failures=[]; observed %r" % (v,))
    # persistent: new connection to same file sees them
    db2 = Database(path)
    lst2 = api(db2, "list_import_invariants")("t")
    if {str(d["id"]) for d in lst2} != set(map(str, ids)):
        fail("invariants must persist in the database file; a new Database(path) lists %r" % (lst2,))
    # violate non-aggregate (per-row): negative age
    db.execute("insert into t values (3, -5)"); db.conn.commit()
    v = api(db, "validate_import_invariants")("t")
    fl = v.get("failures")
    if v.get("valid") is not False or not isinstance(fl, list) or [str(f["id"]) for f in fl] != [str(i1)]:
        fail("after inserting a row with age=-5, expected valid=False with exactly the failure for 'age >= 0' (id %s); observed %r" % (i1, v))
    f = fl[0]
    if f.get("expression", "").strip() != "age >= 0" or "error" not in f:
        fail("each failure must be {id, expression, error}; observed %r" % (f,))
    # violate aggregate: delete rows so COUNT(*) < 2
    db.execute("delete from t where id in (1,2)"); db.conn.commit()
    v = api(db, "validate_import_invariants")("t")
    if v.get("valid") is not False or str(i2) not in [str(f["id"]) for f in v["failures"]]:
        fail("with 1 row left, aggregate invariant 'COUNT(*) >= 2' should fail; observed %r" % (v,))
    # select form falsy
    api(db, "remove_import_invariant")("t", i1)
    api(db, "remove_import_invariant")("t", i2)
    add("t", "SELECT COUNT(*) > 100")
    v = api(db, "validate_import_invariants")("t")
    if v.get("valid") is not False or len(v["failures"]) != 1:
        fail("SELECT-form invariant 'SELECT COUNT(*) > 100' with 1 row should fail (one failure); observed %r" % (v,))
    # remove
    lst = api(db, "list_import_invariants")("t")
    if str(i1) in [str(d["id"]) for d in lst] or str(i2) in [str(d["id"]) for d in lst]:
        fail("remove_import_invariant('t', id) did not remove the invariant; list shows %r" % (lst,))
    ok()
except SystemExit:
    raise
except Exception as e:
    err(e)
