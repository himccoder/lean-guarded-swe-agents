from lib import *

def main():
    c = conn(); a = c.channel(); b = c.channel()
    prep(a, 'q'); prep(a, 'q2')
    consume(a, 'q', 'tC', prio=None)           # default priority 0, registered 1st
    consume(b, 'q', 'tB', prio=3)              # 2nd
    consume(a, 'q', 'tA', prio=0)              # explicit 0, 3rd
    consume(b, 'q', 'tD', prio=3)              # 4th
    consume(a, 'q2', 'tE', prio=1)
    info = call(a, 'consumer_info', 'q')
    if tags(info) != ['tB', 'tD', 'tC', 'tA']:
        fail("non-SAC queue 'q', consumers registered tC(default), tB(x-priority 3), tA(0), tD(3): "
             f"consumer_info('q') expected tag order ['tB','tD','tC','tA'] (priority desc, registration order on ties), got {tags(info)}")
    for d in info:
        need_keys(d, ['queue', 'consumer_tag', 'priority', 'is_active'], 'consumer_info entry')
    pr = {d['consumer_tag']: d['priority'] for d in info}
    if pr != {'tB': 3, 'tD': 3, 'tC': 0, 'tA': 0} or any(d['queue'] != 'q' for d in info):
        fail(f"consumer_info('q') priorities/queue wrong (default priority must be 0): {info}")
    if tags(call(b, 'consumer_info', 'q')) != tags(info):
        fail("consumer_info('q') seen from the other channel differs: consumer state must be shared across channels")
    if call(a, 'get_active_consumer', 'q') != 'tB':
        fail(f"non-SAC queue: get_active_consumer('q') expected 'tB' (highest priority, first registered), got {call(a, 'get_active_consumer', 'q')!r}")
    if call(a, 'get_consumer_priority', 'tB') != 3 or call(a, 'get_consumer_priority', 'tC') != 0 or call(a, 'get_consumer_priority', 'nope') is not None:
        fail("get_consumer_priority expected tB->3, tC->0, unknown tag->None")
    if call(a, 'get_consumer_count', 'q') != 4 or call(a, 'get_consumer_count', 'q2') != 1 or call(a, 'get_consumer_count') != 5:
        fail(f"get_consumer_count expected q=4, q2=1, all=5; got {call(a, 'get_consumer_count', 'q')}, {call(a, 'get_consumer_count', 'q2')}, {call(a, 'get_consumer_count')}")
    if call(a, 'consumer_priority_map', 'q') != {'tB': 3, 'tD': 3, 'tC': 0, 'tA': 0}:
        fail(f"consumer_priority_map('q') expected tag->priority for all 4 consumers, got {call(a, 'consumer_priority_map', 'q')}")
    allinfo = call(a, 'consumer_info')
    if sorted(tags(allinfo)) != ['tA', 'tB', 'tC', 'tD', 'tE']:
        fail(f"consumer_info() without queue expected all 5 consumers, got tags {sorted(tags(allinfo))}")
    mine = call(a, 'list_consumers')
    if sorted(tags(mine)) != ['tA', 'tC', 'tE']:
        fail(f"list_consumers() on channel a (which registered tC, tA, tE) expected only its own consumers, got {sorted(tags(mine))}")
    for d in mine:
        need_keys(d, ['queue', 'consumer_tag', 'priority', 'is_active'], 'list_consumers entry')
    if list(api(a, 'consumer_tags')) != ['tA', 'tC', 'tE']:
        fail(f"consumer_tags on channel a expected sorted ['tA','tC','tE'], got {list(api(a, 'consumer_tags'))}")
    snap = call(a, 'consumer_registry_snapshot')
    if not isinstance(snap, dict) or set(snap) != {'q', 'q2'}:
        fail(f"consumer_registry_snapshot() expected dict keyed by queue ['q','q2'], got {snap!r}")
    for d in snap['q']:
        need_keys(d, ['consumer_tag', 'priority', 'is_active'], 'consumer_registry_snapshot entry')
    if sorted(d['consumer_tag'] for d in snap['q']) != ['tA', 'tB', 'tC', 'tD']:
        fail(f"consumer_registry_snapshot()['q'] expected the 4 consumers, got {snap['q']}")
run(main)
