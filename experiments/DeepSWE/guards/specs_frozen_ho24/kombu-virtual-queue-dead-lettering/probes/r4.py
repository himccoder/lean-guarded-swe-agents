from lib import *
import time


def main():
    c, ch = channel()
    m1 = ch.prepare_message('a', properties={'expiration': '5000'})
    m2 = ch.prepare_message('b', properties={'expiration': '1000'})
    m0 = ch.prepare_message('c')
    p1, p2 = m1['properties'].get('x-expires-at'), m2['properties'].get('x-expires-at')
    need(isinstance(p1, (int, float)) and isinstance(p2, (int, float)), "prepare_message with properties expiration='5000' must store numeric properties['x-expires-at']; got %r and %r" % (p1, p2))
    d = p1 - p2
    need(3.5 <= d <= 4.5 or 3500 <= d <= 4500, 'x-expires-at for expiration 5000ms vs 1000ms should differ by about 4 s, differ by %r' % (d,))
    need(m0['properties'].get('x-expires-at') is None, 'message without expiration must not get x-expires-at, got %r' % (m0['properties'].get('x-expires-at'),))

    ex, q, qn = uniq('ex'), uniq('q'), uniq('qn')
    topo(ch, q, {'x-message-ttl': 20000}, ex, 'k')
    topo(ch, qn, {}, ex, 'kn')
    publish(ch, ex, 'k', 'queue-ttl')
    publish(ch, ex, 'k', 'msg-ttl', properties={'expiration': '60000'})
    publish(ch, ex, 'kn', 'no-ttl')
    a = get(ch, q); b = get(ch, q); n = get(ch, qn)
    need(a is not None and b is not None and n is not None, 'messages published through direct exchange were not delivered')
    ra, rb, rn = remaining(ch, a), remaining(ch, b), remaining(ch, n)
    need(ra is not None and 15 <= ra <= 20.5, 'queue x-message-ttl=20000ms applied to message without expiration: message_ttl_remaining expected ~20 (seconds), got %r' % (ra,))
    need(rb is not None and 55 <= rb <= 60.5, "per-message expiration '60000' must take precedence over queue TTL 20000: message_ttl_remaining expected ~60, got %r" % (rb,))
    need(rn is None, 'message without any TTL: message_ttl_remaining expected None, got %r' % (rn,))

    # independent expiry across queues with different TTLs, same publish
    ex2, qa, qb = uniq('ex'), uniq('qa'), uniq('qb')
    topo(ch, qa, {'x-message-ttl': 10000}, ex2, 'k')
    topo(ch, qb, {'x-message-ttl': 40000}, ex2, 'k')
    publish(ch, ex2, 'k', 'fan')
    ma, mb = get(ch, qa), get(ch, qb)
    need(ma is not None and mb is not None, 'one publish to a direct exchange with two bound queues must deliver to both')
    ra, rb = remaining(ch, ma), remaining(ch, mb)
    need(ra is not None and rb is not None and 8 <= ra <= 10.5 and 36 <= rb <= 40.5, 'one publish delivered to queues with TTL 10s and 40s must give independent expiry; message_ttl_remaining observed %r and %r (expected ~10 and ~40)' % (ra, rb))

    # topic exchange
    ext, qt = uniq('ext'), uniq('qt')
    ch.exchange_declare(ext, 'topic')
    ch.queue_declare(queue=qt, arguments={'x-message-ttl': 10000})
    ch.queue_bind(qt, ext, 'a.*')
    publish(ch, ext, 'a.b', 'topic')
    mt = get(ch, qt)
    need(mt is not None, 'message published to topic exchange with matching binding was not delivered')
    rt = remaining(ch, mt)
    need(rt is not None and 8 <= rt <= 10.5, 'queue TTL must apply for topic exchange destinations; message_ttl_remaining expected ~10, got %r' % (rt,))

    # Channel.put(queue, message) directly
    qp = uniq('qp')
    topo(ch, qp, {'x-message-ttl': 10000})
    try:
        mp = ch.prepare_message('direct-put')
        ch._inplace_augment_message(mp, '', qp)
    except Exception as e:
        raise NoInfo('could not build message for put: %r' % (e,))
    ch.put(qp, mp)
    g = get(ch, qp)
    need(g is not None, 'Channel.put(queue, message) did not enqueue the message')
    rg = remaining(ch, g)
    need(rg is not None and 8 <= rg <= 10.5, 'Channel.put(queue, message) must apply queue x-message-ttl=10000: remaining expected ~10, got %r' % (rg,))

run(main)
