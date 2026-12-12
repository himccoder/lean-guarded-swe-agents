import sys, traceback, inspect
from datetime import datetime, timezone
from fastapi import FastAPI, APIRouter, Response
from fastapi.testclient import TestClient

SUN = datetime(2031, 3, 15, 12, 30, 0, tzinfo=timezone.utc)
SUN_H = "Sat, 15 Mar 2031 12:30:00 GMT"
DEP = datetime(2030, 1, 2, 3, 4, 5, tzinfo=timezone.utc)
DEP_H = "Wed, 02 Jan 2030 03:04:05 GMT"
SUN2 = datetime(2032, 7, 4, 8, 0, 0, tzinfo=timezone.utc)
SUN2_H = "Sun, 04 Jul 2032 08:00:00 GMT"
DEP2 = datetime(2029, 11, 5, 6, 7, 8, tzinfo=timezone.utc)
DEP2_H = "Mon, 05 Nov 2029 06:07:08 GMT"

fails = []
def fail(msg):
    fails.append(msg)

def h(resp, name):
    return resp.headers.get(name)

def iso_eq(s, dt):
    try:
        return datetime.fromisoformat(s.replace("Z", "+00:00")) == dt
    except Exception:
        return False

def op(app, path, method="get"):
    return app.openapi()["paths"][path][method]

def guarded(fn):
    """Run fn; TypeError about unexpected keyword = missing interface = violation."""
    try:
        fn()
    except TypeError as e:
        if "unexpected keyword" in str(e) or "got an unexpected" in str(e):
            fail("interface missing: %s" % e)
        else:
            fail("unexpected TypeError: %s" % e)
    except ImportError as e:
        fail("import failed: %s" % e)
    except Exception as e:
        tb = traceback.format_exc().strip().splitlines()
        fail("unexpected %s: %s" % (type(e).__name__, str(e)[:200]))

def finish():
    if fails:
        for m in fails[:5]:
            print(m)
        sys.exit(1)
    sys.exit(0)

def mw_app(app):
    """Add the tracking middleware via app.add_middleware; return (TestClient, middleware instance)."""
    from fastapi.middleware.deprecation import DeprecationTrackingMiddleware
    app.add_middleware(DeprecationTrackingMiddleware)
    c = TestClient(app)
    c.get("/__guard_warmup__")  # builds the middleware stack (404, unrelated)
    node = app.middleware_stack
    seen = 0
    while node is not None and seen < 20:
        if isinstance(node, DeprecationTrackingMiddleware):
            return c, node
        node = getattr(node, "app", None)
        seen += 1
    raise RuntimeError("could not locate DeprecationTrackingMiddleware instance in middleware stack")
