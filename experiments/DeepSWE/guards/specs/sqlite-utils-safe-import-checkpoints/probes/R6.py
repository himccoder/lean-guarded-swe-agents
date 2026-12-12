from lib import *
# non-invariant failures (SQL/insert error) mid-batch: partial work and schema changes rolled back
try:
    path, db = newdb()
    db.execute("create table t (id integer primary key, name text)")
    db.execute("insert into t values (1, 'x')"); db.conn.commit()
    api(db, "enable_safe_import")()
    api(db, "add_import_invariant")("t", "COUNT(*) >= 1")
    ins = api(db, "safe_bulk_insert")
    before = schema(path, ["t"])
    recs = [{"id": 100 + i, "name": "n"} for i in range(120)] + [{"id": 1, "name": "dup"}]
    r = ins("t", recs)   # last row violates the primary key
    if not isinstance(r, dict) or r.get("success") is not False:
        fail("safe_bulk_insert with a duplicate primary key (strict=False) should return success=False; observed %r" % (r,))
    if not (isinstance(r.get("checkpoint_id"), str) and r["checkpoint_id"]) or not isinstance(r.get("failures"), list) or not isinstance(r.get("error_report"), str):
        fail("failure result must have checkpoint_id (str), failures (list, may be empty), error_report (str); observed %r" % (r,))
    n = fresh_rows(path, "select count(*) from t")
    if n != [(1,)]:
        fail("after a failed safe_bulk_insert (duplicate pk at the last row) all 120 earlier rows must be rolled back; expected 1 row, observed %r" % (n,))
    # strict: rollback then raise
    try:
        ins("t", recs, strict=True)
    except Exception as e:
        pass
    else:
        fail("safe_bulk_insert(..., strict=True) with a duplicate primary key should raise; it returned normally")
    n = fresh_rows(path, "select count(*) from t")
    if n != [(1,)]:
        fail("strict failed safe_bulk_insert must roll back before raising; expected 1 row, observed %r" % (n,))
    # strict invariant failure message mentions validation/invariant
    api(db, "add_import_invariant")("t", "id < 1000")
    try:
        ins("t", [{"id": 5000, "name": "z"}], strict=True)
    except Exception as e:
        m = str(e).lower()
        if "valid" not in m and "invariant" not in m:
            fail("strict invariant failure message must contain 'valid'/'validation'/'invariant'; got %r" % (str(e),))
    else:
        fail("safe_bulk_insert(..., strict=True) violating invariant 'id < 1000' should raise; it returned normally")
    if fresh_rows(path, "select count(*) from t") != [(1,)]:
        fail("strict invariant failure must roll back the inserted row")
    ok()
except SystemExit:
    raise
except Exception as e:
    err(e)
