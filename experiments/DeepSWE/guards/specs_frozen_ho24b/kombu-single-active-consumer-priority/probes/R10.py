from lib import *

def main():
    c = conn(); a = c.channel()
    prep(a, 'q', sac=True); prep(a, 'other')
    call(a, 'clear_consumer_events')
    consume(a, 'q', 'A', prio=0, on_cancel=lambda t: None)
    consume(a, 'q', 'B', prio=5)
    consume(a, 'other', 'O')
    ev = call(a, 'consumer_events')
    for e in ev:
        need_keys(e, ['type', 'queue', 'consumer_tag', 'priority', 'timestamp'], 'consumer event')
    def find(evs, typ, tag):
        return [e for e in evs if e['type'] == typ and e['consumer_tag'] == tag]
    for t, pr, q in (('A', 0, 'q'), ('B', 5, 'q'), ('O', 0, 'other')):
        fe = find(ev, 'registered', t)
        if len(fe) != 1 or fe[0]['queue'] != q or fe[0]['priority'] != pr:
            fail(f"expected exactly one 'registered' event for consumer {t!r} (queue {q!r}, priority {pr}); consumer_events() = {ev}")
    d = find(ev, 'demoted', 'A')
    if len(d) != 1 or d[0]['queue'] != 'q':
        fail(f"B (priority 5) registered on SAC queue where A (0) was active: expected one 'demoted' event for A; got events {[(e['type'], e['consumer_tag']) for e in ev]}")
    qev = call(a, 'consumer_events', 'q')
    if any(e['queue'] != 'q' for e in qev) or not find(qev, 'registered', 'A') or find(qev, 'registered', 'O'):
        fail(f"consumer_events('q') should contain only events of queue 'q'; got {qev}")
    rev = call(a, 'consumer_events', event_type='registered')
    if not rev or any(e['type'] != 'registered' for e in rev):
        fail(f"consumer_events(event_type='registered') should contain only registered events; got {rev}")
    if call(a, 'consumer_events', 'q', 'demoted') != [e for e in ev if e['queue'] == 'q' and e['type'] == 'demoted']:
        fail("consumer_events('q', 'demoted') should filter by both queue and type")
    n0 = len(call(a, 'consumer_events'))
    call(a, 'promote_consumer', 'q', 'A')
    pe = [e for e in call(a, 'consumer_events', 'q') if e['consumer_tag'] == 'A' and e['type'] in ('promoted', 'activated')]
    if not pe:
        fail("promote_consumer('q','A') succeeded but no 'promoted' (or 'activated') event for A was logged")
    a.basic_cancel('A')
    allev = call(a, 'consumer_events')
    ce = find(allev, 'cancelled', 'A')
    if len(ce) != 1:
        fail(f"basic_cancel('A') expected one 'cancelled' event for A; events: {[(e['type'], e['consumer_tag']) for e in allev]}")
    ia = [i for i, e in enumerate(allev) if e['consumer_tag'] == 'A' and e['type'] == 'registered'][0]
    ic = [i for i, e in enumerate(allev) if e['consumer_tag'] == 'A' and e['type'] == 'cancelled'][0]
    if not ia < ic:
        fail("events are not in chronological order: A 'cancelled' appears before A 'registered'")
    a.basic_cancel('B')
    after = [e for e in call(a, 'consumer_events', 'q') if e['type'] in ('promoted', 'activated')]
    # nothing left on the queue to promote: no further requirement
    call(a, 'clear_consumer_events')
    if call(a, 'consumer_events') != []:
        fail(f"clear_consumer_events() should empty the log; consumer_events() = {call(a, 'consumer_events')}")
run(main)
