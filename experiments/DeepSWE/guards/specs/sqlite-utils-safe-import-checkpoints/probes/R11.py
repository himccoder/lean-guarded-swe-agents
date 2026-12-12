from cli import *
try:
    path, db = newdb()
    db.execute("create table t (id integer primary key, age integer)")
    db.execute("insert into t values (1, 10)"); db.execute("insert into t values (2, 20)"); db.conn.commit(); db.close()
    for c in (["enable-safe-import", path], ["add-import-invariant", path, "t", "age >= 0"]):
        rc, out = run(*c)
        if rc != 0:
            fail("setup command %r failed with exit %s: %s" % (c[0], rc, out.strip()[:200]))
    ages = lambda: fresh_rows(path, "select id, age from t order by id")
    sql = "update t set age = :age where id = :id"
    rc, out = run("bulk", path, sql, "-", "--safe-mode", stdin=json.dumps([{"id": 1, "age": 11}, {"id": 2, "age": 22}]))
    if rc != 0 or ages() != [(1, 11), (2, 22)]:
        fail("bulk --safe-mode with an UPDATE and valid data must exit 0 and commit; exit %s, rows %r, %s" % (rc, ages(), out.strip()[:200]))
    rc, out = run("bulk", path, sql, "-", "--safe-mode", stdin=json.dumps([{"id": 1, "age": 111}, {"id": 2, "age": -5}]))
    if rc == 0:
        fail("bulk --safe-mode with an UPDATE violating invariant 'age >= 0' must exit non-zero; it exited 0")
    if ages() != [(1, 11), (2, 22)]:
        fail("failed bulk --safe-mode must roll back all updates; expected [(1,11),(2,22)], observed %r" % (ages(),))
    # bulk with insert statement + csv
    rc, out = run("bulk", path, "insert into t (id, age) values (:id, :age)", "-", "--csv", "--safe-mode", stdin="id,age\n8,80\n9,-9\n")
    if rc == 0 or len(ages()) != 2:
        fail("bulk --safe-mode INSERT violating invariant must exit non-zero and roll back; exit %s, rows %r" % (rc, ages()))
    # SQL error mid-way
    rc, out = run("bulk", path, "insert into t (id, age) values (:id, :age)", "-", "--safe-mode", stdin=json.dumps([{"id": 30, "age": 1}, {"id": 1, "age": 1}]))
    if rc == 0 or len(ages()) != 2:
        fail("bulk --safe-mode with a duplicate-pk error on 2nd row must exit non-zero and roll back the 1st; exit %s, rows %r" % (rc, ages()))
    ok()
except SystemExit:
    raise
except Exception as e:
    err(e)
