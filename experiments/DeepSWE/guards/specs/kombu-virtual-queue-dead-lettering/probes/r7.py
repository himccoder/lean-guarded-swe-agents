from lib import *


def dl_reasons(ch, dlq):
    out = []
    while True:
        x = get(ch, dlq)
        if x is None:
            return sorted(out)
        d = death(x)
        out.append((text(x.body), d[0].get('reason') if d else None))


def setup(ch):
    ex, q, dlx, dlq = uniq('ex'), uniq('q'), uniq('dlx'), uniq('dlq')
    ch.exchange_declare(dlx, 'direct')
    topo(ch, dlq, {}, dlx, 'k')
    topo(ch, q, {'x-dead-letter-exchange': dlx}, ex, 'k')
    for body, exp in (('E1', '50'), ('L1', None), ('E2', '50'), ('L2', None)):
        publish(ch, ex, 'k', body, properties={'expiration': exp} if exp else None)
    sleep_past(50)
    return q, dlq


def main():
    c, ch = channel()
    ex, q = uniq('ex'), uniq('q')
    topo(ch, q, {}, ex, 'k')
    mplain = publish(ch, ex, 'k', 'plain')
    r = remaining(ch, mplain)
    need(r is None, 'message_ttl_remaining of message without TTL should be None, got %r' % (r,))
    mlive = publish(ch, ex, 'k', 'live', properties={'expiration': '60000'})
    mdead = publish(ch, ex, 'k', 'dead', properties={'expiration': '1'})
    time.sleep(0.3)
    r1, r2 = remaining(ch, mlive), remaining(ch, mdead)
    need(r1 is not None and 55 <= r1 <= 60.5, "message_ttl_remaining for expiration '60000' expected ~60 seconds, got %r" % (r1,))
    need(r2 is not None and r2 < 0, "message_ttl_remaining for an expired message (expiration '1', 0.3 s ago) must be negative, got %r" % (r2,))
    ch.queue_purge(q)
    need(ch.drain_expired(q) == 0, 'drain_expired on an empty queue should return 0')

    for name, fn in (('drain_expired', lambda ch, q: ch.drain_expired(q)),
                     ('memory expire_messages', lambda ch, q: ch.expire_messages(q))):
        q, dlq = setup(ch)
        n = fn(ch, q)
        need(n == 2, '%s(queue) with 2 expired of 4 messages should return 2, returned %r' % (name, n))
        left = drain_bodies(ch, q)
        need(left == ['L1', 'L2'], '%s must leave surviving messages [L1, L2] intact in order, queue holds %r' % (name, left))
        dl = dl_reasons(ch, dlq)
        need(dl == [('E1', 'expired'), ('E2', 'expired')], "%s must dead-letter expired messages with reason 'expired'; DLX queue holds %r" % (name, dl))

run(main)
