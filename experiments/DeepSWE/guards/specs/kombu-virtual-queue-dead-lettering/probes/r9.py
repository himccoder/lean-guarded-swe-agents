from lib import *


def main():
    c, ch = channel()
    # queue without DLX: reject drops silently
    ex, q = uniq('ex'), uniq('q')
    topo(ch, q, {}, ex, 'k')
    publish(ch, ex, 'k', 'a')
    m = get(ch, q, no_ack=False)
    ch.basic_reject(m.delivery_tag, requeue=False)
    need(ch._size(q) == 0, 'reject(requeue=False) on queue without DLX must discard the message; queue size %r' % (ch._size(q),))
    publish(ch, ex, 'k', 'b')
    m = get(ch, q, no_ack=True)
    call_dead_letter(ch, m, q, 'rejected')   # must not raise
    # DLX exchange that does not exist: silently dropped, no exception
    ex2, q2 = uniq('ex'), uniq('q')
    topo(ch, q2, {'x-dead-letter-exchange': uniq('ghost')}, ex2, 'k')
    publish(ch, ex2, 'k', 'c')
    m = get(ch, q2, no_ack=False)
    ch.basic_reject(m.delivery_tag, requeue=False)
    need(ch._size(q2) == 0, 'reject with a non-existent DLX exchange must silently drop the message; queue size %r' % (ch._size(q2),))
    # an expired message with a missing DLX exchange does not break basic_get
    publish(ch, ex2, 'k', 'e', properties={'expiration': '30'})
    publish(ch, ex2, 'k', 'f')
    sleep_past(30)
    g = get(ch, q2)
    need(g is not None and text(g.body) == 'f', 'basic_get must skip an expired message even when its DLX exchange does not exist; got %r' % (None if g is None else text(g.body),))
    # positive control: this probe requires the DLX feature to exist at all
    ex3, q3, dlx, dlq = uniq('ex'), uniq('q'), uniq('dlx'), uniq('dlq')
    ch.exchange_declare(dlx, 'direct')
    topo(ch, dlq, {}, dlx, 'k')
    topo(ch, q3, {'x-dead-letter-exchange': dlx}, ex3, 'k')
    publish(ch, ex3, 'k', 'p')
    m = get(ch, q3, no_ack=False)
    ch.basic_reject(m.delivery_tag, requeue=False)
    d = get(ch, dlq)
    need(d is not None and text(d.body) == 'p', 'control: reject with x-dead-letter-exchange configured must deliver to the DLX queue')

run(main)
