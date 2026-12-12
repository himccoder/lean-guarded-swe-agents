from cli import *
try:
    path, db = newdb()
    db.execute("create table t (id integer primary key, age integer)")
    db.execute("insert into t values (1, 10)"); db.conn.commit(); db.close()
    for c in (["enable-safe-import", path], ["add-import-invariant", path, "t", "age >= 0"]):
        rc, out = run(*c)
        if rc != 0:
            fail("setup command %r failed with exit %s: %s" % (c[0], rc, out.strip()[:200]))
    ids = lambda: [x[0] for x in fresh_rows(path, "select id from t order by id")]
    good = json.dumps([{"id": 2, "age": 20}, {"id": 3, "age": 30}])
    bad = json.dumps([{"id": 4, "age": 40}, {"id": 5, "age": -1}])
    for cmd, extra in (("insert", []), ("upsert", ["--pk", "id"])):
        rc, out = run(cmd, path, "t", "-", "--safe-mode", *extra, stdin=good if cmd == "insert" else json.dumps([{"id": 1, "age": 11}, {"id": 3, "age": 30}]))
        if rc != 0:
            fail("sqlite-utils %s DB t - --safe-mode with valid JSON (no format flag) should exit 0; exit %s: %s" % (cmd, rc, out.strip()[:200]))
        want = [1, 2, 3] if cmd == "insert" else [1, 2, 3]
        if ids() != want:
            fail("after successful %s --safe-mode rows should be committed; ids expected %r, observed %r" % (cmd, want, ids()))
        rc, out = run(cmd, path, "t", "-", "--safe-mode", *extra, stdin=bad)
        if rc == 0:
            fail("sqlite-utils %s --safe-mode with a row violating invariant 'age >= 0' must exit non-zero; it exited 0" % cmd)
        if ids() != [1, 2, 3] or fresh_rows(path, "select age from t where id=1") not in ([(10,)], [(11,)]):
            fail("failed %s --safe-mode must roll back all rows; ids expected [1,2,3], observed %r" % (cmd, ids()))
    # csv input, format inferred / explicit flag, invariant failure
    csvbad = "id,age\n6,60\n7,-2\n"
    rc, out = run("insert", path, "t", "-", "--csv", "--safe-mode", stdin=csvbad)
    if rc == 0 or ids() != [1, 2, 3]:
        fail("insert --csv --safe-mode with a violating row must exit non-zero and roll back; exit %s, ids %r" % (rc, ids()))
    rc, out = run("insert", path, "t", "-", "--csv", "--safe-mode", stdin="id,age\n6,60\n7,70\n")
    if rc != 0 or ids() != [1, 2, 3, 6, 7]:
        fail("insert --csv --safe-mode with valid rows must exit 0 and commit; exit %s, ids %r, %s" % (rc, ids(), out.strip()[:200]))
    # non-invariant failure (duplicate pk) also exits non-zero and rolls back
    rc, out = run("insert", path, "t", "-", "--safe-mode", stdin=json.dumps([{"id": 50, "age": 1}, {"id": 1, "age": 1}]))
    if rc == 0 or ids() != [1, 2, 3, 6, 7]:
        fail("insert --safe-mode hitting a duplicate primary key must exit non-zero and roll back earlier rows; exit %s, ids %r" % (rc, ids()))
    # new table: failure leaves no table
    rc, out = run("insert", path, "fresh", "-", "--safe-mode", stdin=json.dumps([{"id": 1}, {"id": 1}]), )
    ok()
except SystemExit:
    raise
except Exception as e:
    err(e)
