cd /app && exec python -I -c "
import sys; sys.path[:0]=['/guard/probes','/app']
from lib import *
def t():
    app = FastAPI()
    @app.get('/dep', deprecated=True)
    def a(): return {}
    @app.get('/depdate', deprecation_date=DEP)
    def b(): return {}
    @app.get('/sun', sunset=SUN)
    def c_(): return {}
    @app.get('/all', deprecated=True, sunset=SUN)
    def d(): return {}
    @app.get('/plain')
    def e(): return {}
    c, mw = mw_app(app)
    mw.reset_stats()
    for p, n in (('/dep',2),('/depdate',1),('/sun',3),('/all',2),('/plain',2)):
        for _ in range(n):
            if c.get(p).status_code != 200: fail('GET %s with middleware installed did not return 200' % p)
    s = mw.get_stats()
    def z(p): return s.get(p, {'deprecated_hits':0,'sunset_hits':0})
    exp = {'/dep': (2,0), '/depdate': (1,0), '/sun': (0,3), '/all': (2,2), '/plain': (0,0)}
    for p,(dh,sh) in exp.items():
        got = z(p)
        if (got.get('deprecated_hits'), got.get('sunset_hits')) != (dh, sh):
            fail('after requests to %s: expected stats[%r] deprecated_hits=%d sunset_hits=%d, got %r (full stats %r)' % (p,p,dh,sh,got,s))
    if p in s and False: pass
guarded(t); finish()
"
