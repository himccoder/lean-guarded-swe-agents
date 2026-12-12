cd /app && PYTHONPATH=/guard/probes exec python -I -c "
import sys; sys.path[:0]=['/guard/probes','/app']
from lib import *
def t():
    app = FastAPI()
    @app.get('/old', deprecated=True)
    def old(): return {'a': 1}
    @app.get('/new')
    def new(): return {'a': 1}
    @app.post('/oldpost', deprecated=True)
    def oldpost(): return {'a': 1}
    c = TestClient(app)
    r = c.get('/old')
    if r.status_code != 200 or h(r,'Deprecation') != 'true':
        fail('GET /old (deprecated=True): expected 200 with header Deprecation: true, got status %s Deprecation=%r' % (r.status_code, h(r,'Deprecation')))
    r = c.post('/oldpost')
    if h(r,'Deprecation') != 'true':
        fail('POST /oldpost (deprecated=True): expected Deprecation: true, got %r' % h(r,'Deprecation'))
    r = c.get('/new')
    if r.status_code != 200 or r.json() != {'a': 1} or h(r,'Deprecation') or h(r,'Sunset') or h(r,'Link'):
        fail('GET /new (not deprecated): expected 200 body {\"a\":1} and no Deprecation/Sunset/Link headers, got %s %s %r' % (r.status_code, r.text[:60], dict(r.headers)))
    if r.status_code==200 and h(c.get('/old'),'content-type') != 'application/json':
        fail('deprecated route should still return its normal JSON content-type')
    o = app.openapi()['paths']
    if o['/old']['get'].get('deprecated') is not True: fail('openapi: /old get must still have deprecated: true')
    if 'deprecated' in o['/new']['get']: fail('openapi: /new must not be marked deprecated')
    for k in o['/new']['get']:
        if k.startswith('x-'): fail('openapi: non-deprecated /new must have no x- extension, found %s' % k)
guarded(t); finish()
"
