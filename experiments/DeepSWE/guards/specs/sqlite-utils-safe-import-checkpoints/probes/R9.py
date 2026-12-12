from cli import *
try:
    path, db = newdb()
    db.execute("create table t (id integer primary key, age integer)")
    db.execute("insert into t values (1, 10)"); db.conn.commit(); db.close()
    for c in ("enable-safe-import", "disable-safe-import", "add-import-invariant", "remove-import-invariant", "list-import-invariants", "validate-import-invariants"):
        rc, out = run(c, "--help")
        if rc != 0:
            fail("sqlite-utils %s --help should exit 0 (command must exist); exit %s: %s" % (c, rc, out.strip()[:200]))
    rc, out = run("enable-safe-import", path)
    if rc != 0:
        fail("sqlite-utils enable-safe-import DB should exit 0; exit %s: %s" % (rc, out.strip()[:200]))
    rc, out = run("add-import-invariant", path, "t", "age >= 0")
    rc2, out2 = run("add-import-invariant", path, "t", "COUNT(*) >= 1")
    if rc != 0 or rc2 != 0:
        fail("sqlite-utils add-import-invariant DB TABLE SQL should exit 0; exits %s,%s: %s" % (rc, rc2, (out + out2).strip()[:200]))
    d = Database(path)
    inv = {str(x["id"]): x["expression"] for x in api(d, "list_import_invariants")("t")}
    if len(inv) != 2:
        fail("after two add-import-invariant commands, Database.list_import_invariants('t') should have 2 entries; observed %r" % (inv,))
    id_age = [k for k, v in inv.items() if "age" in v][0]
    id_cnt = [k for k, v in inv.items() if "COUNT" in v.upper()][0]
    rc, out = run("list-import-invariants", path, "t")
    if rc != 0 or id_age not in out or "age >= 0" not in out or id_cnt not in out or "COUNT(*) >= 1" not in out:
        fail("list-import-invariants DB t should exit 0 and print each invariant's id and SQL; exit %s, output %r" % (rc, out[:300]))
    rc, out = run("validate-import-invariants", path, "t")
    if rc != 0:
        fail("validate-import-invariants must always exit 0 (even when passing); exit %s: %s" % (rc, out[:200]))
    # make age invariant fail
    d.execute("insert into t values (2, -4)"); d.conn.commit()
    rc, out = run("validate-import-invariants", path, "t")
    if rc != 0:
        fail("validate-import-invariants must exit 0 even when invariants fail; exit %s: %s" % (rc, out[:200]))
    if id_age not in out:
        fail("validate-import-invariants output must list the failing invariant id %s; output %r" % (id_age, out[:300]))
    if id_cnt in out:
        fail("validate-import-invariants output must not list passing invariant id %s as failing; output %r" % (id_cnt, out[:300]))
    rc, out = run("remove-import-invariant", path, "t", id_age)
    if rc != 0 or [x["id"] for x in api(Database(path), "list_import_invariants")("t") if str(x["id"]) == id_age]:
        fail("remove-import-invariant DB t ID should exit 0 and remove it; exit %s: %s" % (rc, out[:200]))
    rc, out = run("disable-safe-import", path)
    if rc != 0:
        fail("sqlite-utils disable-safe-import DB should exit 0; exit %s: %s" % (rc, out.strip()[:200]))
    ok()
except SystemExit:
    raise
except Exception as e:
    err(e)
