from lib import *


def setup(ch, dlq_rk, extra=None):
    ex, q, dlx, dlq = uniq('ex'), uniq('q'), uniq('dlx'), uniq('dlq')
    ch.exchange_declare(dlx, 'direct')
    topo(ch, dlq, {}, dlx, dlq_rk)
    args = {'x-dead-letter-exchange': dlx}
    args.update(extra or {})
    topo(ch, q, args, ex, 'orig-rk')
    return ex, q, dlx, dlq


def main():
    c, ch = channel()
    # 1. reject(requeue=False): original routing key preserved, expiration cleared, delivery_info updated
    ex, q, dlx, dlq = setup(ch, 'orig-rk')
    publish(ch, ex, 'orig-rk', 'a', properties={'expiration': '60000'})
    m = get(ch, q, no_ack=False)
    need(m is not None, 'message published through direct exchange was not delivered')
    ch.basic_reject(m.delivery_tag, requeue=False)
    need(ch._size(q) == 0, 'rejected message (requeue=False) must leave the source queue')
    d = get(ch, dlq)
    need(d is not None and text(d.body) == 'a', "reject(requeue=False) on a queue with x-dead-letter-exchange must route the message to the DLX (queue bound with the original routing key 'orig-rk'); DLX queue got %r" % (None if d is None else text(d.body),))
    di = d.delivery_info or {}
    need(di.get('exchange') == dlx and di.get('routing_key') == 'orig-rk', "dead-lettered message delivery_info should be exchange=%r routing_key='orig-rk'; got %r / %r" % (dlx, di.get('exchange'), di.get('routing_key')))
    need(not d.properties.get('expiration') and d.properties.get('x-expires-at') is None, "dead-lettered message must have 'expiration' and 'x-expires-at' cleared; got expiration=%r x-expires-at=%r" % (d.properties.get('expiration'), d.properties.get('x-expires-at')))
    # 2. x-dead-letter-routing-key overrides
    ex2, q2, dlx2, dlq2 = setup(ch, 'new-rk', {'x-dead-letter-routing-key': 'new-rk'})
    trap = uniq('trap')
    topo(ch, trap, {}, dlx2, 'orig-rk')
    publish(ch, ex2, 'orig-rk', 'b')
    m = get(ch, q2, no_ack=False)
    ch.basic_reject(m.delivery_tag, requeue=False)
    d = get(ch, dlq2)
    need(d is not None and text(d.body) == 'b', "with x-dead-letter-routing-key='new-rk' a rejected message must reach the queue bound to the DLX with 'new-rk'; got %r" % (None if d is None else text(d.body),))
    need((d.delivery_info or {}).get('routing_key') == 'new-rk', "delivery_info.routing_key should be 'new-rk' (the x-dead-letter-routing-key), got %r" % ((d.delivery_info or {}).get('routing_key'),))
    need(get(ch, trap) is None, "message must not also be routed with the original routing key when x-dead-letter-routing-key is set")
    # 3. requeue=True restores normally
    ex3, q3, dlx3, dlq3 = setup(ch, 'orig-rk')
    publish(ch, ex3, 'orig-rk', 'c')
    m = get(ch, q3, no_ack=False)
    ch.basic_reject(m.delivery_tag, requeue=True)
    need(get(ch, dlq3) is None, 'reject(requeue=True) must not dead-letter')
    back = get(ch, q3)
    need(back is not None and text(back.body) == 'c', 'reject(requeue=True) must restore the message to its queue')
    # 4. Channel.dead_letter(message, queue, reason) directly
    ex4, q4, dlx4, dlq4 = setup(ch, 'orig-rk')
    publish(ch, ex4, 'orig-rk', 'd')
    m = get(ch, q4, no_ack=True)
    call_dead_letter(ch, m, q4, 'rejected')
    d = get(ch, dlq4)
    need(d is not None and text(d.body) == 'd', "Channel.dead_letter(message, queue, 'rejected') must route the message to the queue's DLX; DLX queue got %r" % (None if d is None else text(d.body),))
    dd = death(d)
    need(dd and dd[0].get('reason') == 'rejected', "x-death reason should be 'rejected', got %r" % (dd,))

run(main)
