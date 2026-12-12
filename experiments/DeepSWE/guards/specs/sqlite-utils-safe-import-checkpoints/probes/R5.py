from lib import *
try:
    path, db = newdb()
    db.execute("create table t (id integer primary key, age integer)")
    db.execute("insert into t values (1, 10)"); db.conn.commit()
    api(db, "enable_safe_import")()
    api(db, "add_import_invariant")("t", "age >= 0")
    ins = api(db, "safe_bulk_insert")
    # success
    r = ins("t", [{"id": 2, "age": 20}, {"id": 3, "age": 30}])
    if not isinstance(r, dict) or r.get("success") is not True:
        fail("safe_bulk_insert('t', valid rows) should return {'success': True}; observed %r" % (r,))
    if fresh_rows(path, "select id from t order by id") != [(1,), (2,), (3,)]:
        fail("successful safe_bulk_insert must be committed (visible to a new connection); saw %r" % fresh_rows(path, "select id from t order by id"))
    # invariant failure, many rows (batch partially valid): all rolled back
    bad = [{"id": 10 + i, "age": 5} for i in range(150)] + [{"id": 999, "age": -1}]
    r = ins("t", bad)
    if not isinstance(r, dict) or r.get("success") is not False:
        fail("safe_bulk_insert with a row violating 'age >= 0' should return success=False (strict=False); observed %r" % (r,))
    if not (isinstance(r.get("checkpoint_id"), str) and r["checkpoint_id"]) or not isinstance(r.get("failures"), list) or not isinstance(r.get("error_report"), str):
        fail("failure result must have checkpoint_id (str), failures (list), error_report (str); observed %r" % (r,))
    if not r["failures"]:
        fail("an invariant violation should produce a non-empty 'failures' list; observed %r" % (r,))
    if fresh_rows(path, "select id from t order by id") != [(1,), (2,), (3,)]:
        fail("after failed safe_bulk_insert the table must be exactly as before ([1,2,3]); saw %r" % fresh_rows(path, "select id from t order by id"))
    # failed insert creating a NEW table (with invariant added afterwards is impossible); use non-invariant error
    r = ins("brand_new", [{"id": 1, "name": "a"}, {"id": 2, "name": "b"}])
    if r.get("success") is not True or fresh_rows(path, "select count(*) from brand_new") != [(2,)]:
        fail("safe_bulk_insert into a new table should succeed and create it; observed %r" % (r,))
    ok()
except SystemExit:
    raise
except Exception as e:
    err(e)
