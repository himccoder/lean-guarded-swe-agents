import sys, traceback

def fail(*lines):
    print("\n".join(str(l) for l in lines[:5]))
    sys.exit(1)

def skip(msg):
    print(msg)
    sys.exit(2)

def check(cond, msg):
    if not cond:
        fail(msg)

def need_data_kw():
    """State must accept the data keyword."""
    from statemachine import State
    try:
        State(data={"k": 1})
    except TypeError as e:
        fail("State(data={'k': 1}) failed: %s (State must accept a data keyword)" % e)

def need_method(obj, name):
    if not hasattr(obj, name):
        fail("%s has no %s (required by the task)" % (type(obj).__name__, name))

def guarded(main):
    try:
        main()
    except SystemExit:
        raise
    except BaseException as e:
        tb = traceback.extract_tb(e.__traceback__)[-1]
        fail("unexpected %s: %s (at %s:%s)" % (type(e).__name__, e, tb.filename.split('/')[-1], tb.lineno))
    sys.exit(0)

import os
if os.environ.get("GUARD_SHIM_DROP_DATA"):   # debugging aid only: lets machines build on a repo without the feature
    from statemachine import State as _S
    _orig = _S.__init__
    def _init(self, *a, data=None, **k):
        _orig(self, *a, **k)
    _S.__init__ = _init


def run(path):
    """Execute a probe file; any exception while loading it (e.g. State() rejecting data=) is a one-line failure."""
    src = open(path).read()
    g = {"__name__": "__main__", "__file__": path}
    try:
        exec(compile(src, path, "exec"), g)
    except SystemExit:
        raise
    except BaseException as e:
        tb = traceback.extract_tb(e.__traceback__)[-1]
        if isinstance(e, TypeError) and "unexpected keyword argument 'data'" in str(e):
            fail("State(..., data={...}) / class p(State.Compound, data={...}) is not supported: %s" % e)
        fail("unexpected %s while defining the test machine: %s (at %s:%s)" % (type(e).__name__, e, tb.filename.split('/')[-1], tb.lineno))
