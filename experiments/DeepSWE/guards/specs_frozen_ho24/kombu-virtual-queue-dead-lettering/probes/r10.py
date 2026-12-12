from lib import *


def link(ch, src, dlx_name, dst, rk='k0'):
    ch.exchange_declare(dlx_name, 'direct')
    ch.queue_bind(dst, dlx_name, rk)


def main():
    c, ch = channel()
    ex = uniq('ex')
    A, B, C = uniq('A'), uniq('B'), uniq('C')
    topo(ch, A, {'x-dead-letter-exchange': 'dx1' + A})
    topo(ch, B, {'x-dead-letter-exchange': 'dx2' + A})
    topo(ch, C, {})
    link(ch, A, 'dx1' + A, B)
    link(ch, B, 'dx2' + A, C)
    ch.exchange_declare(ex, 'direct')
    ch.queue_bind(A, ex, 'k0')
    publish(ch, ex, 'k0', 'm')
    m = get(ch, A, no_ack=False)
    ch.basic_reject(m.delivery_tag, requeue=False)
    m = get(ch, B, no_ack=False)
    need(m is not None, 'rejected message was not dead-lettered to the next queue')
    d = death(m)
    need(len(d) == 1, 'after one dead-letter event x-death should be a list with 1 entry, got %r' % (m.headers.get('x-death'),))
    e = d[0]
    need(e.get('queue') == A and e.get('reason') == 'rejected' and e.get('exchange') == ex and e.get('count') == 1 and isinstance(e.get('count'), int) and 'time' in e and 'routing-key' in e,
         "x-death entry should have queue=%r reason='rejected' exchange=%r count=1 (int) plus 'routing-key' and 'time'; got %r" % (A, ex, e))
    h = m.headers
    need(h.get('x-first-death-reason') == 'rejected' and h.get('x-first-death-queue') == A and h.get('x-first-death-exchange') == ex,
         'x-first-death-reason/-queue/-exchange should be rejected/%s/%s, got %r/%r/%r' % (A, ex, h.get('x-first-death-reason'), h.get('x-first-death-queue'), h.get('x-first-death-exchange')))
    ch.basic_reject(m.delivery_tag, requeue=False)
    m2 = get(ch, C, no_ack=True)
    need(m2 is not None, 'message rejected from the second queue was not dead-lettered onward')
    d = death(m2)
    need(len(d) == 2 and {x.get('queue') for x in d} == {A, B} and all(x.get('count') == 1 for x in d),
         'after dead-lettering from a different queue a new x-death entry must be appended (expect 2 entries for %r and %r, each count 1); got %r' % (A, B, d))
    h = m2.headers
    need(h.get('x-first-death-reason') == 'rejected' and h.get('x-first-death-queue') == A and h.get('x-first-death-exchange') == ex,
         'x-first-death-* must never be overwritten; after 2nd death got %r/%r/%r' % (h.get('x-first-death-reason'), h.get('x-first-death-queue'), h.get('x-first-death-exchange')))
    # different reason from same queue appends a new entry; same queue+reason increments count
    A2, B2 = uniq('A'), uniq('B')
    topo(ch, A2, {'x-dead-letter-exchange': 'dx' + A2})
    topo(ch, B2, {})
    link(ch, A2, 'dx' + A2, B2)
    ch.exchange_declare(ex, 'direct'); ch.queue_bind(A2, ex, 'k0')
    prior = {'queue': A2, 'reason': 'rejected', 'exchange': ex, 'routing-key': 'k0', 'count': 2, 'time': 1.0}
    publish(ch, ex, 'k0', 'm2', headers={'x-death': [dict(prior)]})
    m = get(ch, A2, no_ack=False)
    ch.basic_reject(m.delivery_tag, requeue=False)
    r = get(ch, B2)
    if r is None:
        raise NoInfo('message carrying a pre-existing x-death entry was not routed onward (possibly treated as a cycle)')
    d = death(r)
    need(len(d) == 1 and d[0].get('count') == 3, "same queue+reason must increment count: pre-existing entry count 2, after another 'rejected' from the same queue expected 1 entry with count 3; got %r" % (d,))
    # reason 'expired' from a queue already listed with 'rejected' appends
    A3, B3 = uniq('A'), uniq('B')
    topo(ch, A3, {'x-dead-letter-exchange': 'dx' + A3})
    topo(ch, B3, {})
    link(ch, A3, 'dx' + A3, B3)
    ch.queue_bind(A3, ex, 'k3')
    prior = {'queue': A3, 'reason': 'rejected', 'exchange': ex, 'routing-key': 'k3', 'count': 1, 'time': 1.0}
    publish(ch, ex, 'k3', 'm3', headers={'x-death': [dict(prior)]}, properties={'expiration': '30'})
    sleep_past(30)
    get(ch, A3)
    r = get(ch, B3)
    if r is None:
        raise NoInfo('expired message carrying a pre-existing x-death entry was not routed onward')
    d = death(r)
    need(len(d) == 2 and sorted(x.get('reason') for x in d) == ['expired', 'rejected'] and all(x.get('count') == 1 for x in d), "different reason from the same queue must append a new x-death entry (expect 2 entries rejected+expired, count 1 each); got %r" % (d,))

run(main)
