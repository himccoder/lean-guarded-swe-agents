cd /app && exec python -I -c "
import sys, inspect; sys.path[:0]=['/guard/probes','/app']
from lib import *
from fastapi.routing import APIRoute
NEW = ['sunset','deprecation_date','successor_url']
missing = []
def chk(label, fn):
    try: params = inspect.signature(fn).parameters
    except Exception as e:
        missing.append('%s: cannot inspect (%s)' % (label, e)); return
    m = [p for p in NEW if p not in params]
    if m: missing.append('%s lacks parameter(s) %s' % (label, ','.join(m)))
chk('FastAPI.__init__', FastAPI.__init__)
chk('FastAPI.include_router', FastAPI.include_router)
chk('FastAPI.add_api_route', FastAPI.add_api_route)
chk('FastAPI.api_route', FastAPI.api_route)
chk('APIRouter.__init__', APIRouter.__init__)
chk('APIRouter.include_router', APIRouter.include_router)
chk('APIRouter.add_api_route', APIRouter.add_api_route)
chk('APIRouter.api_route', APIRouter.api_route)
chk('APIRoute.__init__', APIRoute.__init__)
for m in ['get','put','post','delete','options','head','patch','trace']:
    chk('FastAPI.%s' % m, getattr(FastAPI, m))
    chk('APIRouter.%s' % m, getattr(APIRouter, m))
for x in missing[:5]: fail(x)
if len(missing) > 5: fail('... and %d more APIs missing sunset/deprecation_date/successor_url' % (len(missing)-5))
for label, fn in (('FastAPI.include_router', FastAPI.include_router), ('APIRouter.include_router', APIRouter.include_router), ('FastAPI.__init__', FastAPI.__init__), ('APIRouter.__init__', APIRouter.__init__)):
    if 'deprecated' not in inspect.signature(fn).parameters: fail('%s lost its deprecated parameter' % label)
finish()
"
