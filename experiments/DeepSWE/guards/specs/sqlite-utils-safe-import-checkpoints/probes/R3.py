from lib import *
try:
    path, db = newdb()
    db.execute("create table a (id integer primary key, v text)")
    db.execute("insert into a values (1,'base')"); db.conn.commit()
    api(db, "enable_safe_import")()
    mk = api(db, "create_import_checkpoint")
    def rows(): return db.execute("select id from a order by id").fetchall()
    outer = mk()
    db.execute("insert into a values (2,'outer')")
    inner = mk()
    db.execute("insert into a values (3,'inner')")
    db.execute("create table c (x)")
    api(db, "rollback_to_checkpoint")(inner)
    if rows() != [(1,), (2,)] or "c" in db.table_names():
        fail("nested: rolling back the inner checkpoint should undo only the inner changes; expected ids [1,2] and no table c, observed %r, tables %r" % (rows(), db.table_names()))
    inner2 = mk()
    db.execute("insert into a values (4,'inner2')")
    api(db, "commit_checkpoint")(inner2)
    if rows() != [(1,), (2,), (4,)]:
        fail("nested: after committing inner checkpoint rows should be [1,2,4], observed %r" % rows())
    api(db, "rollback_to_checkpoint")(outer)
    if rows() != [(1,)]:
        fail("nested: rolling back the outer checkpoint after the inner was committed must undo everything since outer; expected ids [1], observed %r" % rows())
    ok()
except SystemExit:
    raise
except Exception as e:
    err(e)
