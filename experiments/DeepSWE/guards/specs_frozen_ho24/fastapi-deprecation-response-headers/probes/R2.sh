cd /app && exec python -I -c "
import sys; sys.path[:0]=['/guard/probes','/app']
from lib import *
def t():
    app = FastAPI()
    @app.get('/s', deprecated=True, sunset=SUN)
    def s(): return {}
    @app.get('/s_only', sunset=SUN)
    def s2(): return {}
    @app.get('/none', deprecated=True)
    def n(): return {}
    c = TestClient(app)
    r = c.get('/s')
    if h(r,'Sunset') != SUN_H: fail('GET /s (sunset=2031-03-15T12:30:00Z): expected Sunset: %s, got %r' % (SUN_H, h(r,'Sunset')))
    if h(r,'Deprecation') != 'true': fail('GET /s (deprecated=True, sunset set): expected Deprecation: true, got %r' % h(r,'Deprecation'))
    r = c.get('/s_only')
    if h(r,'Sunset') != SUN_H: fail('GET /s_only (sunset set, no deprecated): expected Sunset: %s, got %r' % (SUN_H, h(r,'Sunset')))
    r = c.get('/none')
    if h(r,'Sunset') is not None: fail('GET /none (no sunset): expected no Sunset header, got %r' % h(r,'Sunset'))
    o = app.openapi()['paths']
    v = o['/s']['get'].get('x-sunset')
    if not isinstance(v,str) or not iso_eq(v, SUN): fail('openapi /s get: expected x-sunset ISO 8601 equal to 2031-03-15T12:30:00+00:00, got %r' % (v,))
    if 'x-sunset' in o['/none']['get']: fail('openapi /none: x-sunset must be absent when sunset not set')
guarded(t); finish()
"
