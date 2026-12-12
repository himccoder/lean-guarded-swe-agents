cd /app && exec python -I -c "
import sys; sys.path[:0]=['/guard/probes','/app']
from lib import *
def t():
    app = FastAPI()
    @app.get('/abs', deprecated=True, successor_url='https://example.com/v2/abs')
    def a(): return {}
    @app.get('/rel', successor_url='/v2/rel')
    def r_(): return {}
    @app.get('/nolink', deprecated=True)
    def n(): return {}
    c = TestClient(app)
    r = c.get('/abs')
    exp = '<https://example.com/v2/abs>; rel=\"successor-version\"'
    if h(r,'Link') != exp: fail('GET /abs (successor_url absolute): expected Link: %s, got %r' % (exp, h(r,'Link')))
    r = c.get('/rel')
    exp = '<https://example.com/v2/abs>'
    exp = '<' + '/v2/rel' + '>; rel=\"successor-version\"'
    if h(r,'Link') != exp: fail('GET /rel (successor_url relative): expected Link: %s, got %r' % (exp, h(r,'Link')))
    if h(c.get('/nolink'),'Link') is not None: fail('GET /nolink: expected no Link header')
    o = app.openapi()['paths']
    if o['/abs']['get'].get('x-successor-url') != 'https://example.com/v2/abs': fail('openapi /abs: expected x-successor-url https://example.com/v2/abs, got %r' % o['/abs']['get'].get('x-successor-url'))
    if o['/rel']['get'].get('x-successor-url') != '/v2/rel': fail('openapi /rel: expected x-successor-url /v2/rel, got %r' % o['/rel']['get'].get('x-successor-url'))
    if 'x-successor-url' in o['/nolink']['get']: fail('openapi /nolink: x-successor-url must be absent')
guarded(t); finish()
"
