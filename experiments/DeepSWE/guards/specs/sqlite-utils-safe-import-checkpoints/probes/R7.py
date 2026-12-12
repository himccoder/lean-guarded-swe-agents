from lib import *
try:
    path, db = newdb()
    db.execute("create table t (id integer primary key, age integer)")
    db.execute("insert into t values (1, 10)"); db.execute("insert into t values (2, 20)"); db.conn.commit()
    api(db, "enable_safe_import")()
    api(db, "add_import_invariant")("t", "age >= 0")
    up = api(db, "safe_bulk_upsert")
    r = up("t", [{"id": 1, "age": 11}, {"id": 3, "age": 33}], pk="id")
    if not isinstance(r, dict) or r.get("success") is not True:
        fail("safe_bulk_upsert('t', rows, pk='id') with valid rows should return {'success': True}; observed %r" % (r,))
    if fresh_rows(path, "select id, age from t order by id") != [(1, 11), (2, 20), (3, 33)]:
        fail("safe_bulk_upsert success should update id=1 and insert id=3 and commit; saw %r" % fresh_rows(path, "select id, age from t order by id"))
    r = up("t", [{"id": 2, "age": 22}, {"id": 4, "age": 44}, {"id": 1, "age": -9}], pk="id")
    if not isinstance(r, dict) or r.get("success") is not False or not r.get("failures") \
       or not (isinstance(r.get("checkpoint_id"), str) and r["checkpoint_id"]) or not isinstance(r.get("error_report"), str):
        fail("safe_bulk_upsert with a row violating 'age >= 0' should return success=False with checkpoint_id, non-empty failures, error_report; observed %r" % (r,))
    got = fresh_rows(path, "select id, age from t order by id")
    if got != [(1, 11), (2, 20), (3, 33)]:
        fail("failed safe_bulk_upsert must restore exact previous rows [(1,11),(2,20),(3,33)]; observed %r" % (got,))
    try:
        up("t", [{"id": 2, "age": 22}, {"id": 1, "age": -9}], pk="id", strict=True)
    except Exception as e:
        m = str(e).lower()
        if "valid" not in m and "invariant" not in m:
            fail("strict safe_bulk_upsert invariant failure message must contain valid/validation/invariant; got %r" % (str(e),))
    else:
        fail("safe_bulk_upsert(..., strict=True) violating an invariant should raise; it returned normally")
    if fresh_rows(path, "select id, age from t order by id") != [(1, 11), (2, 20), (3, 33)]:
        fail("strict failed safe_bulk_upsert must roll back before raising")
    ok()
except SystemExit:
    raise
except Exception as e:
    err(e)
