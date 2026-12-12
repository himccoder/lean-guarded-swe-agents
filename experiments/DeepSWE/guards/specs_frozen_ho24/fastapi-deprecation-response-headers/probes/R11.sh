cd /app && exec python -I -c "
import sys; sys.path[:0]=['/guard/probes','/app']
from lib import *
def t():
    app = FastAPI()
    rt = APIRouter(deprecated=True)
    @rt.get('/keep')
    def k(): return {}
    @rt.get('/off', deprecated=False)
    def off(): return {}
    app.include_router(rt)
    cl = TestClient(app)
    if h(cl.get('/keep'),'Deprecation') != 'true': fail('GET /keep (router deprecated=True, route omits): expected Deprecation: true')
    r = cl.get('/off')
    if h(r,'Deprecation') is not None:
        fail('GET /off: route declares deprecated=False explicitly (route-level has highest precedence over router deprecated=True); expected no Deprecation header, got %r' % h(r,'Deprecation'))
    if app.openapi()['paths']['/off']['get'].get('deprecated'):
        fail('openapi /off: explicit route deprecated=False should win over router deprecated=True')
guarded(t); finish()
"
