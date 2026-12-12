cd /app && exec python -I -c "
import sys; sys.path[:0]=['/guard/probes','/app']
from lib import *
def t():
    app = FastAPI()
    @app.get('/d', deprecation_date=DEP)
    def d(): return {}
    @app.get('/both', deprecated=True, deprecation_date=DEP, sunset=SUN)
    def b(): return {}
    @app.get('/plain', deprecated=True)
    def p(): return {}
    c = TestClient(app)
    r = c.get('/d')
    if h(r,'Deprecation') != DEP_H: fail('GET /d (deprecation_date=2030-01-02T03:04:05Z): expected Deprecation: %s, got %r' % (DEP_H, h(r,'Deprecation')))
    r = c.get('/both')
    if h(r,'Deprecation') != DEP_H: fail('GET /both (deprecated=True AND deprecation_date set): deprecation_date takes precedence, expected Deprecation: %s, got %r' % (DEP_H, h(r,'Deprecation')))
    if h(r,'Sunset') != SUN_H: fail('GET /both: expected Sunset: %s, got %r' % (SUN_H, h(r,'Sunset')))
    if h(c.get('/plain'),'Deprecation') != 'true': fail('GET /plain (deprecated=True only): expected Deprecation: true')
    o = app.openapi()['paths']
    v = o['/d']['get'].get('x-deprecation-date')
    if not isinstance(v,str) or not iso_eq(v, DEP): fail('openapi /d get: expected x-deprecation-date ISO 8601 equal to 2030-01-02T03:04:05+00:00, got %r' % (v,))
    if 'x-deprecation-date' in o['/plain']['get']: fail('openapi /plain: x-deprecation-date must be absent when not set')
guarded(t); finish()
"
