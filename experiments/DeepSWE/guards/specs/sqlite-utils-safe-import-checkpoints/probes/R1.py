from lib import *
try:
    NotEnabled = exc_class("SafeImportNotEnabledError")
    path, db = newdb()
    db.execute("create table a (id integer primary key, v text)")
    db.execute("create table gone (id integer primary key)")
    db.execute("insert into a values (1,'x')")
    db.execute("insert into gone values (5)")
    db.execute("create index a_v on a(v)")
    db.execute("create trigger a_trg after insert on a begin select 1; end")
    db.conn.commit()
    names = ["a", "gone", "b", "a_v", "a_trg"]
    before = schema(path, names)
    # disabled -> raises
    r = raises(lambda: api(db, "create_import_checkpoint")(), NotEnabled)
    if r is not True:
        fail("create_import_checkpoint() while safe import is disabled should raise SafeImportNotEnabledError; got %r" % r)
    api(db, "enable_safe_import")()
    cid = api(db, "create_import_checkpoint")()
    if not isinstance(cid, str) or not cid:
        fail("create_import_checkpoint() should return a non-empty id, got %r" % (cid,))
    # data + schema changes
    db.execute("insert into a values (2,'y')")
    db.execute("update a set v='zz' where id=1")
    db.execute("alter table a add column extra text")
    db.execute("create table b (id integer primary key)")
    db.execute("insert into b values (1)")
    db.execute("drop index a_v")
    db.execute("drop trigger a_trg")
    db.execute("create index a_extra on a(extra)")
    db.execute("create trigger b_trg after insert on b begin select 1; end")
    db.execute("drop table gone")
    api(db, "rollback_to_checkpoint")(cid)
    rows = list(db.execute("select id, v from a order by id").fetchall())
    if rows != [(1, "x")]:
        fail("after rollback_to_checkpoint, table a rows expected [(1,'x')], observed %r" % rows)
    gone = db.execute("select id from gone").fetchall() if "gone" in db.table_names() else None
    if gone != [(5,)]:
        fail("after rollback_to_checkpoint, dropped table 'gone' should be restored with row (5,); observed %r" % (gone,))
    db.conn.commit()
    after = schema(path, names)
    if after != before:
        fail("schema (tables/columns/indexes/triggers) differs after rollback_to_checkpoint",
             "expected %r" % (before,), "observed %r" % (after,))
    # fresh connection sees pre-state too
    if fresh_rows(path, "select id,v from a order by id") != [(1, "x")]:
        fail("a fresh connection does not see the pre-checkpoint rows after rollback")
    ok()
except SystemExit:
    raise
except Exception as e:
    err(e)
