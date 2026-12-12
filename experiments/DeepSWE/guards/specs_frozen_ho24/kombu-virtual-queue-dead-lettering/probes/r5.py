from lib import *


def reasons(ch, q):
    out = []
    while True:
        m = get(ch, q)
        if m is None:
            return out
        d = death(m)
        out.append((text(m.body), d[0].get('reason') if d else None, d[0].get('queue') if d else None))


def check(ch, ex, kind, rk, pub_rk):
    q, dlq, dlx = uniq('q'), uniq('dlq'), uniq('dlx')
    ch.exchange_declare(dlx, 'direct')
    topo(ch, dlq, {}, dlx, pub_rk)
    ch.exchange_declare(ex, kind)
    ch.queue_declare(queue=q, arguments={'x-max-length': 2, 'x-dead-letter-exchange': dlx})
    ch.queue_bind(q, ex, rk)
    for i in range(1, 5):
        publish(ch, ex, pub_rk, 'm%d' % i)
        need(ch._size(q) <= 2, '%s exchange, x-max-length=2: queue holds %d messages after publishing m%d' % (kind, ch._size(q), i))
    left = drain_bodies(ch, q)
    need(left == ['m3', 'm4'], '%s exchange, x-max-length=2 after publishing m1..m4: queue should hold [m3, m4] (oldest evicted first), holds %r' % (kind, left))
    dl = reasons(ch, dlq)
    need([x[0] for x in dl] == ['m1', 'm2'], '%s exchange: evicted messages m1,m2 should be dead-lettered to the DLX queue; DLX queue holds %r' % (kind, [x[0] for x in dl]))
    need(all(x[1] == 'maxlen' and x[2] == q for x in dl), "evicted messages need x-death entry with reason 'maxlen' and queue %r; observed (body, reason, queue) %r" % (q, dl))


def main():
    c, ch = channel()
    check(ch, uniq('dx'), 'direct', 'k', 'k')
    check(ch, uniq('tx'), 'topic', 'o.*', 'o.x')
    # no DLX: oldest dropped silently
    q, ex = uniq('q'), uniq('ex')
    topo(ch, q, {'x-max-length': 1}, ex, 'k')
    publish(ch, ex, 'k', 'a')
    publish(ch, ex, 'k', 'b')
    left = drain_bodies(ch, q)
    need(left == ['b'], 'x-max-length=1 without DLX: after publishing a then b queue should hold [b], holds %r' % (left,))

run(main)
