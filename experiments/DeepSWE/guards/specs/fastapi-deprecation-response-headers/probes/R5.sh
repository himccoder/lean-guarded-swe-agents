cd /app && exec python -I -c "
import sys; sys.path[:0]=['/guard/probes','/app']
from lib import *
def t():
    app = FastAPI()
    @app.get('/pre', deprecated=True, sunset=SUN, successor_url='/v2/pre')
    def pre():
        return Response(content='x', headers={'deprecation': 'custom-dep', 'SUNSET': 'custom-sun', 'Link': '<https://x/next>; rel=\"next\"'})
    @app.get('/lnk', successor_url='/v2/lnk')
    def lnk():
        return Response(content='x', headers={'link': '<https://x/prev>; rel=\"prev\"'})
    @app.get('/dd', deprecation_date=DEP)
    def dd():
        return Response(content='x', headers={'Deprecation': 'keepme'})
    c = TestClient(app)
    r = c.get('/pre')
    if h(r,'Deprecation') != 'custom-dep': fail('GET /pre: handler set Deprecation: custom-dep; expected it preserved, got %r' % h(r,'Deprecation'))
    if h(r,'Sunset') != 'custom-sun': fail('GET /pre: handler set header SUNSET: custom-sun (different case); expected preserved (case-insensitive), got %r' % h(r,'Sunset'))
    exp = '<https://x/next>; rel=\"next\", </v2/pre>; rel=\"successor-version\"'
    if h(r,'Link') != exp: fail('GET /pre: existing Link must be merged by appending \", <new_link>\"; expected %r, got %r' % (exp, h(r,'Link')))
    r = c.get('/lnk')
    exp = '<https://x/prev>; rel=\"prev\", </v2/lnk>; rel=\"successor-version\"'
    if r.headers.get_list('link') != [exp]: fail('GET /lnk: handler set lowercase link header; expected single merged Link %r, got %r' % (exp, r.headers.get_list('link')))
    r = c.get('/dd')
    if r.headers.get_list('deprecation') != ['keepme']: fail('GET /dd: handler set Deprecation: keepme, expected exactly that single value preserved, got %r' % r.headers.get_list('deprecation'))
guarded(t); finish()
"
