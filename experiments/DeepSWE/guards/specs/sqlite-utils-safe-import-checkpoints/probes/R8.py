from lib import *
import io
try:
    path, db = newdb()
    db.execute("create table t (id integer primary key, age integer)")
    db.execute("insert into t values (1, 10)"); db.conn.commit()
    api(db, "enable_safe_import")()
    api(db, "add_import_invariant")("t", "age >= 0")
    ic, ij = api(db, "import_csv"), api(db, "import_json")
    good = os.path.join(TMP, "good.csv"); open(good, "w").write("id,age\n2,20\n3,30\n")
    badp = os.path.join(TMP, "bad.csv"); open(badp, "w").write("id,age\n4,40\n5,-1\n")
    def ids(): return [x[0] for x in fresh_rows(path, "select id from t order by id")]
    r = ic("t", good, safe_mode=True)
    if r.get("success") is not True or ids() != [1, 2, 3]:
        fail("import_csv('t', path, safe_mode=True) valid file should return success=True and commit rows; observed %r, ids %r" % (r, ids()))
    r = ic("t", badp, safe_mode=True)
    if r.get("success") is not False or ids() != [1, 2, 3] or not r.get("failures") or not r.get("checkpoint_id") or not isinstance(r.get("error_report"), str):
        fail("import_csv(path) with a row age=-1 and safe_mode=True should return success=False (+checkpoint_id, failures, error_report) and leave ids [1,2,3]; observed %r, ids %r" % (r, ids()))
    r = ic("t", io.StringIO("id,age\n6,60\n5,-1\n"), safe_mode=True)
    if r.get("success") is not False or ids() != [1, 2, 3]:
        fail("import_csv(text file-like) violating invariant should return success=False and roll back; observed %r, ids %r" % (r, ids()))
    r = ic("t", io.StringIO("id,age\n7,70\n"), safe_mode=True)
    if r.get("success") is not True or ids() != [1, 2, 3, 7]:
        fail("import_csv(text file-like) valid should succeed; observed %r, ids %r" % (r, ids()))
    try:
        ic("t", badp, safe_mode=True, strict=True)
    except Exception as e:
        m = str(e).lower()
        if "valid" not in m and "invariant" not in m:
            fail("strict import_csv invariant failure message must mention valid/validation/invariant; got %r" % (str(e),))
    else:
        fail("import_csv(..., safe_mode=True, strict=True) violating an invariant should raise")
    if ids() != [1, 2, 3, 7]:
        fail("strict import_csv failure must roll back; ids %r" % (ids(),))
    # json
    r = ij("t", [{"id": 8, "age": 80}, {"id": 9, "age": 90}], safe_mode=True)
    if r.get("success") is not True or ids() != [1, 2, 3, 7, 8, 9]:
        fail("import_json('t', list of dicts, safe_mode=True) valid should return success=True and commit; observed %r, ids %r" % (r, ids()))
    r = ij("t", [{"id": 20, "age": 1}, {"id": 21, "age": -3}], safe_mode=True)
    if r.get("success") is not False or ids() != [1, 2, 3, 7, 8, 9] or not r.get("failures"):
        fail("import_json with a row age=-3 and safe_mode=True should return success=False and roll back; observed %r, ids %r" % (r, ids()))
    try:
        ij("t", [{"id": 20, "age": 1}, {"id": 21, "age": -3}], safe_mode=True, strict=True)
    except Exception as e:
        m = str(e).lower()
        if "valid" not in m and "invariant" not in m:
            fail("strict import_json invariant failure message must mention valid/validation/invariant; got %r" % (str(e),))
    else:
        fail("import_json(..., safe_mode=True, strict=True) violating an invariant should raise")
    if ids() != [1, 2, 3, 7, 8, 9]:
        fail("strict import_json failure must roll back; ids %r" % (ids(),))
    ok()
except SystemExit:
    raise
except Exception as e:
    err(e)
