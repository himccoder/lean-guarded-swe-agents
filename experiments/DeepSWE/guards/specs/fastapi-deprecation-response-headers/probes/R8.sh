cd /app && exec python -I -c "
import sys; sys.path[:0]=['/guard/probes','/app']
from lib import *
from datetime import timedelta
from email.utils import format_datetime
def dts(base): return [base + timedelta(days=i) for i in range(4)]
def http(d): return format_datetime(d, usegmt=True)
SV = dts(SUN); DV = dts(DEP)
U = ['/v2/a','/v2/b','/v2/c','/v2/d']
CASES = {
 'sunset': (SV, lambda r: h(r,'Sunset'), [http(x) for x in SV]),
 'deprecation_date': (DV, lambda r: h(r,'Deprecation'), [http(x) for x in DV]),
 'successor_url': (U, lambda r: h(r,'Link'), ['<%s>; rel=\"successor-version\"' % u for u in U]),
 'deprecated': ([True], lambda r: h(r,'Deprecation'), ['true']),
}
def ep(): return {}
for name,(vals, read, exp) in CASES.items():
    A=vals[0]; B=vals[1%len(vals)]; C=vals[2%len(vals)]; D=vals[3%len(vals)]
    eA,eB,eC,eD = exp[0], exp[1%len(exp)], exp[2%len(exp)], exp[3%len(exp)]
    single = len(vals)==1
    def run(label, build, path, want, name=name, read=read):
        def t():
            app = build()
            r = TestClient(app).get(path)
            got = read(r)
            if got != want:
                fail('[%s] %s: GET %s expected header value %r, got %r' % (name, label, path, want, got))
        guarded(t)
    def b1():
        app = FastAPI(**{name: A}); app.add_api_route('/r', ep, methods=['GET'])
        @app.get('/g')
        def g(): return {}
        rt = APIRouter(); rt.add_api_route('/x', ep, methods=['GET']); app.include_router(rt, prefix='/inc')
        return app
    run('FastAPI(%s=A) inherited by app.add_api_route' % name, b1, '/r', eA)
    run('FastAPI(%s=A) inherited by app.get' % name, b1, '/g', eA)
    run('FastAPI(%s=A) inherited by routes of an included plain router' % name, b1, '/inc/x', eA)
    def b2():
        app = FastAPI(**{name: A}); rt = APIRouter(**{name: B})
        @rt.get('/x')
        def x(): return {}
        app.include_router(rt); return app
    if not single: run('router own default B beats FastAPI(A)', b2, '/x', eB)
    def b3():
        app = FastAPI(); rt = APIRouter(**{name: B}); rt.add_api_route('/x', ep, methods=['GET'])
        @rt.get('/y')
        def y(): return {}
        app.include_router(rt); return app
    run('APIRouter(%s=B): route via add_api_route inherits' % name, b3, '/x', eB)
    run('APIRouter(%s=B): route via decorator inherits' % name, b3, '/y', eB)
    def b4():
        app = FastAPI(); rt = APIRouter(**{name: B})
        @rt.get('/x')
        def x(): return {}
        app.include_router(rt, **{name: C}); return app
    if not single: run('include_router(%s=C) overrides included router own B' % name, b4, '/x', eC)
    def b5():
        app = FastAPI(**{name: A}); rt = APIRouter()
        @rt.get('/x')
        def x(): return {}
        app.include_router(rt, **{name: C}); return app
    if not single: run('include_router(%s=C) overrides FastAPI(A) for omitted route values' % name, b5, '/x', eC)
    def b6():
        app = FastAPI(); rt = APIRouter()
        @rt.get('/x')
        def x(): return {}
        app.include_router(rt, **{name: C}); return app
    run('include_router(%s=C) applies to routes that omit it' % name, b6, '/x', eC)
    def b7():
        app = FastAPI(); inner = APIRouter(**{name: B}); outer = APIRouter(**{name: A})
        @inner.get('/x')
        def x(): return {}
        outer.include_router(inner, prefix='/in'); app.include_router(outer, prefix='/out'); return app
    if not single: run('nested: inner router B beats outer router A', b7, '/out/in/x', eB)
    def b8():
        app = FastAPI(); inner = APIRouter(); outer = APIRouter(**{name: A})
        @inner.get('/x')
        def x(): return {}
        outer.include_router(inner, prefix='/in'); app.include_router(outer, prefix='/out'); return app
    run('nested: inner routes inherit outer router default A', b8, '/out/in/x', eA)
    def b9():
        app = FastAPI(**{name: A}); inner = APIRouter(); outer = APIRouter()
        @inner.get('/x')
        def x(): return {}
        outer.include_router(inner, prefix='/in'); app.include_router(outer, prefix='/out'); return app
    run('nested: FastAPI(A) is outermost default for doubly-nested routes', b9, '/out/in/x', eA)
    def b10():
        app = FastAPI(); rt = APIRouter(**{name: B})
        @rt.get('/x', **{name: D})
        def x(): return {}
        app.include_router(rt, **{name: C}); return app
    if not single: run('route-level D beats include_router C and router B', b10, '/x', eD)
    def b11():
        app = FastAPI(**{name: A}); rt = APIRouter(**{name: B})
        rt.add_api_route('/x', ep, methods=['GET'], **{name: D})
        app.include_router(rt); return app
    if not single: run('route-level D via add_api_route beats router B and FastAPI A', b11, '/x', eD)
finish()
"
