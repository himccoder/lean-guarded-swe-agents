cd /app && exec python -I -c "
import sys; sys.path[:0]=['/guard/probes','/app']
from lib import *
def t():
    app = FastAPI()
    r1 = APIRouter(deprecated=True)
    @r1.get('/a')
    def a(): return {}
    r2 = APIRouter()
    @r2.get('/b')
    def b(): return {}
    r3 = APIRouter()
    @r3.get('/c')
    def c_(): return {}
    app.include_router(r1); app.include_router(r2, deprecated=True); app.include_router(r3, prefix='/p')
    @app.get('/d')
    def d(): return {}
    o = app.openapi()['paths']
    for p in ('/a','/b'):
        if o[p]['get'].get('deprecated') is not True: fail('openapi %s: expected deprecated true (inherited), got %r' % (p, o[p]['get'].get('deprecated')))
    for p in ('/p/c','/d'):
        if 'deprecated' in o[p]['get']: fail('openapi %s: must not be deprecated (no deprecated anywhere), but has %r' % (p, o[p]['get']['deprecated']))
    cl = TestClient(app)
    for p in ('/p/c','/d'):
        r = cl.get(p)
        if r.status_code != 200 or h(r,'Deprecation') is not None or h(r,'Sunset') is not None or h(r,'Link') is not None:
            fail('GET %s not deprecated: expected 200 and no Deprecation/Sunset/Link header, got %s %r' % (p, r.status_code, dict(r.headers)))
guarded(t); finish()
"
