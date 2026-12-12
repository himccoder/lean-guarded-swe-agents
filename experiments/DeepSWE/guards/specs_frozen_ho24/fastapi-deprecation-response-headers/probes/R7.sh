cd /app && exec python -I -c "
import sys; sys.path[:0]=['/guard/probes','/app']
from lib import *
from fastapi import WebSocket
def t():
    app = FastAPI()
    @app.get('/dep', deprecated=True, sunset=SUN)
    def a(): return {}
    @app.websocket('/ws')
    async def ws(websocket: WebSocket):
        await websocket.accept()
        await websocket.send_text('hi')
        await websocket.close()
    c, mw = mw_app(app)
    mw.reset_stats()
    c.get('/dep')
    s1 = mw.get_stats()
    if s1.get('/dep') != {'deprecated_hits':1,'sunset_hits':1}:
        fail('after one GET /dep: expected get_stats()[\"/dep\"] == {\"deprecated_hits\":1,\"sunset_hits\":1}, got %r' % (s1.get('/dep'),))
    # copy semantics
    s1['/dep']['deprecated_hits'] = 999
    s1['/injected'] = {'deprecated_hits':5,'sunset_hits':5}
    s2 = mw.get_stats()
    if '/injected' in s2 or s2.get('/dep',{}).get('deprecated_hits') != 1:
        fail('get_stats() must return a copy: mutating the returned dict changed internal state (now %r)' % (s2,))
    # websocket scope skipped
    try:
        with c.websocket_connect('/ws') as w:
            w.receive_text()
    except Exception as e:
        fail('websocket /ws should still work with the middleware installed: %s: %s' % (type(e).__name__, e))
    s3 = mw.get_stats()
    if '/ws' in s3 and (s3['/ws'].get('deprecated_hits') or s3['/ws'].get('sunset_hits')):
        fail('websocket scopes must not be tracked, but stats has /ws: %r' % s3['/ws'])
    if set(s3) - {'/dep'} - {'/ws'}:
        fail('unexpected extra paths in stats: %r' % sorted(s3))
    mw.reset_stats()
    if mw.get_stats() not in ({},) and any(v.get('deprecated_hits') or v.get('sunset_hits') for v in mw.get_stats().values()):
        fail('after reset_stats(): expected empty/zeroed stats, got %r' % (mw.get_stats(),))
    c.get('/dep'); c.get('/dep')
    if mw.get_stats().get('/dep') != {'deprecated_hits':2,'sunset_hits':2}:
        fail('after reset_stats() then 2 GET /dep: expected counts 2/2, got %r' % (mw.get_stats().get('/dep'),))
guarded(t); finish()
"
