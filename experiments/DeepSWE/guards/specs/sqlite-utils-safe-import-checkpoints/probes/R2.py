from lib import *
try:
    NotFound = exc_class("CheckpointNotFoundError")
    NotActive = exc_class("CheckpointNotActiveError")
    NotEnabled = exc_class("SafeImportNotEnabledError")
    path, db = newdb()
    db.execute("create table a (id integer primary key)"); db.conn.commit()
    api(db, "enable_safe_import")()
    mk = api(db, "create_import_checkpoint")
    c1 = mk(); c2 = mk()
    if c1 == c2:
        fail("two checkpoints returned the same id %r" % c1)
    api(db, "commit_checkpoint")(c1)
    for op in ("commit_checkpoint", "rollback_to_checkpoint"):
        r = raises(lambda: api(db, op)(c1), NotActive)
        if r is not True:
            fail("%s(id) on an already committed checkpoint should raise CheckpointNotActiveError; got %r" % (op, r))
    api(db, "rollback_to_checkpoint")(c2)
    for op in ("commit_checkpoint", "rollback_to_checkpoint"):
        r = raises(lambda: api(db, op)(c2), NotActive)
        if r is not True:
            fail("%s(id) on an already rolled-back checkpoint should raise CheckpointNotActiveError; got %r" % (op, r))
    # unknown ids
    for op in ("commit_checkpoint", "rollback_to_checkpoint", "cleanup_checkpoint"):
        r = raises(lambda: api(db, op)("no-such-checkpoint-id"), NotFound)
        if r is not True:
            fail("%s('no-such-checkpoint-id') should raise CheckpointNotFoundError; got %r" % (op, r))
    # cleanup removes the id (works on finalized id), then it is unknown
    api(db, "cleanup_checkpoint")(c1)
    for op in ("commit_checkpoint", "rollback_to_checkpoint", "cleanup_checkpoint"):
        r = raises(lambda: api(db, op)(c1), NotFound)
        if r is not True:
            fail("after cleanup_checkpoint(id), %s(id) should raise CheckpointNotFoundError; got %r" % (op, r))
    # cleanup of an active checkpoint removes it too
    c3 = mk()
    api(db, "cleanup_checkpoint")(c3)
    r = raises(lambda: api(db, "rollback_to_checkpoint")(c3), NotFound)
    if r is not True:
        fail("after cleanup_checkpoint(active id), rollback_to_checkpoint(id) should raise CheckpointNotFoundError; got %r" % (r,))
    # disable -> create raises again
    api(db, "disable_safe_import")()
    r = raises(lambda: mk(), NotEnabled)
    if r is not True:
        fail("after disable_safe_import(), create_import_checkpoint() should raise SafeImportNotEnabledError; got %r" % (r,))
    ok()
except SystemExit:
    raise
except Exception as e:
    err(e)
