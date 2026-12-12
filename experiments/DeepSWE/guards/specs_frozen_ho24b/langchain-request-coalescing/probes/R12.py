from lib import *

need_feature()
from langchain_core.runnables import RunnableLambda


def dump(g):
    j = g.to_json()
    # node 'metadata' is attached by RunnableBinding-style wrappers and is not part of the graph shape
    return {"nodes": [{k: v for k, v in n.items() if k != "metadata"} for n in j["nodes"]], "edges": j["edges"]}


a = RunnableLambda(lambda x: x + 1, name="inc")
b = RunnableLambda(lambda x: x * 2, name="dbl")
for name, r in (("single RunnableLambda", a), ("RunnableSequence a | b", a | b)):
    try:
        base = dump(r.get_graph())
        wrapped = dump(r.with_coalesce().get_graph())
    except Exception as e:  # noqa: BLE001
        cannot(f"{name}: get_graph().to_json() raised {type(e).__name__}: {e}")
    if base != wrapped:
        fail(f"{name}: with_coalesce().get_graph() must be transparent (identical to the wrapped runnable's graph); wrapped nodes {[n['data'] if 'data' in n else n for n in wrapped['nodes']][:4]} vs plain {[n.get('data', n) for n in base['nodes']][:4]}")
ok()
