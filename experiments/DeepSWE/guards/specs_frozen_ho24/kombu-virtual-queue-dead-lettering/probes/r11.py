from lib import *


def main():
    c, ch = channel()
    need(ch.qos.redelivery_count('no-such-tag') == 0, 'QoS.redelivery_count(unknown tag) must be 0, got %r' % (ch.qos.redelivery_count('no-such-tag'),))
    ex = uniq('ex')
    A, B, C = uniq('A'), uniq('B'), uniq('C')
    topo(ch, A, {'x-dead-letter-exchange': 'dx1' + A})
    topo(ch, B, {'x-dead-letter-exchange': 'dx2' + A})
    topo(ch, C, {})
    for dx, dst in (('dx1' + A, B), ('dx2' + A, C)):
        ch.exchange_declare(dx, 'direct'); ch.queue_bind(dst, dx, 'k0')
    ch.exchange_declare(ex, 'direct'); ch.queue_bind(A, ex, 'k0')
    publish(ch, ex, 'k0', 'm')
    m = get(ch, A, no_ack=False)
    n = ch.qos.redelivery_count(m.delivery_tag)
    need(n == 0, 'redelivery_count for a never dead-lettered delivered message must be 0, got %r' % (n,))
    ch.basic_reject(m.delivery_tag, requeue=False)
    m = get(ch, B, no_ack=False)
    need(m is not None, 'rejected message was not dead-lettered')
    n = ch.qos.redelivery_count(m.delivery_tag)
    need(n == 1, 'redelivery_count after 1 dead-letter event expected 1, got %r' % (n,))
    ch.basic_reject(m.delivery_tag, requeue=False)
    m = get(ch, C, no_ack=False)
    need(m is not None, 'message was not dead-lettered onward')
    n = ch.qos.redelivery_count(m.delivery_tag)
    need(n == 2, 'redelivery_count after 2 dead-letter events (x-death counts 1+1) expected 2, got %r' % (n,))
    # sum of counts, with a pre-existing entry
    A2, B2 = uniq('A'), uniq('B')
    topo(ch, A2, {'x-dead-letter-exchange': 'dx' + A2})
    topo(ch, B2, {})
    ch.exchange_declare('dx' + A2, 'direct'); ch.queue_bind(B2, 'dx' + A2, 'k0')
    ch.queue_bind(A2, ex, 'k5')
    prior = {'queue': uniq('other'), 'reason': 'expired', 'exchange': ex, 'routing-key': 'k5', 'count': 4, 'time': 1.0}
    publish(ch, ex, 'k5', 'm5', headers={'x-death': [prior]})
    m = get(ch, A2, no_ack=False)
    ch.basic_reject(m.delivery_tag, requeue=False)
    m = get(ch, B2, no_ack=False)
    if m is None:
        raise NoInfo('message with pre-existing x-death was not routed onward')
    n = ch.qos.redelivery_count(m.delivery_tag)
    need(n == 5, 'redelivery_count must be the sum of all x-death counts (4 existing + 1 new = 5), got %r' % (n,))

run(main)
