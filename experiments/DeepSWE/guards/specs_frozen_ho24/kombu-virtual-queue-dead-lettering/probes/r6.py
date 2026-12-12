from lib import *


def main():
    c, ch = channel()
    ex, q, dlx, dlq = uniq('ex'), uniq('q'), uniq('dlx'), uniq('dlq')
    ch.exchange_declare(dlx, 'direct')
    topo(ch, dlq, {}, dlx, 'k')
    topo(ch, q, {'x-dead-letter-exchange': dlx}, ex, 'k')
    publish(ch, ex, 'k', 'A', properties={'expiration': '50'})
    publish(ch, ex, 'k', 'B', properties={'expiration': '50'})
    publish(ch, ex, 'k', 'C')
    sleep_past(50)
    m = ch.basic_get(q, no_ack=True)
    need(m is not None and text(m.body) == 'C', 'basic_get should skip the two expired messages A,B and return C; got %r' % (None if m is None else text(m.body),))
    need((m.delivery_info or {}).get('queue') == q, "message from basic_get must carry delivery_info['queue']=%r, got %r" % (q, (m.delivery_info or {}).get('queue')))
    dl = []
    while True:
        x = get(ch, dlq)
        if x is None:
            break
        d = death(x)
        dl.append((text(x.body), d[0].get('reason') if d else None))
    need(sorted(dl) == [('A', 'expired'), ('B', 'expired')], "skipped expired messages must be dead-lettered with reason 'expired'; DLX queue holds %r" % (dl,))
    # all expired, no DLX
    q2, ex2 = uniq('q'), uniq('ex')
    topo(ch, q2, {}, ex2, 'k')
    publish(ch, ex2, 'k', 'X', properties={'expiration': '30'})
    publish(ch, ex2, 'k', 'Y', properties={'expiration': '30'})
    sleep_past(30)
    r = ch.basic_get(q2, no_ack=True)
    need(r is None, 'basic_get when every queued message is expired must return None, got body %r' % (None if r is None else text(r.body),))
    # consume path carries queue in delivery_info
    q3, ex3 = uniq('q'), uniq('ex')
    topo(ch, q3, {}, ex3, 'k')
    publish(ch, ex3, 'k', 'Z')
    seen = []
    ch.basic_consume(q3, True, lambda msg: seen.append(msg), uniq('ct'))
    try:
        c.drain_events(timeout=3)
    except Exception as e:
        raise NoInfo('drain_events failed: %r' % (e,))
    need(seen and (seen[0].delivery_info or {}).get('queue') == q3, "message consumed via basic_consume must carry delivery_info['queue']=%r, got %r" % (q3, (seen[0].delivery_info if seen else 'no message')))

run(main)
