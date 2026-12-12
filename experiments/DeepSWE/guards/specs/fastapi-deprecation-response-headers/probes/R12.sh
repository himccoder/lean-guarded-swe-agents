cd /app && exec python -I -c "
import sys; sys.path[:0]=['/guard/probes','/app']
from lib import *
def t():
    app = FastAPI(sunset=SUN)
    rt = APIRouter(deprecated=True, successor_url='/v2/x')
    @rt.get('/x')
    def x(): return {}
    app.include_router(rt, deprecation_date=DEP)
    c, mw = mw_app(app)
    mw.reset_stats()
    r = c.get('/x')
    exp = {'Deprecation': DEP_H, 'Sunset': SUN_H, 'Link': '</v2/x>; rel=\"successor-version\"'}
    for k,v in exp.items():
        if h(r,k) != v: fail('GET /x with inherited config: expected %s: %s, got %r' % (k, v, h(r,k)))
    if mw.get_stats().get('/x') != {'deprecated_hits':1,'sunset_hits':1}:
        fail('middleware: route /x gets deprecation/sunset only by inheritance; expected stats[\"/x\"] == 1/1, got %r' % mw.get_stats().get('/x'))
    o = app.openapi()['paths']['/x']['get']
    for k in ('x-sunset','x-deprecation-date','x-successor-url'):
        if k not in o: fail('openapi /x get: inherited value missing %s' % k)
guarded(t); finish()
"
