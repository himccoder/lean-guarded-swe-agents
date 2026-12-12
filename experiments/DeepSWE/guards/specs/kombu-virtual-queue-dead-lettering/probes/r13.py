from lib import *
from kombu import Consumer, Exchange, Producer, Queue


def main():
    c, ch = channel()
    # Producer/Consumer round trip, order preserved
    e = Exchange(uniq('pe'))
    q = Queue(uniq('pq'), exchange=e, routing_key='k')
    got = []
    cons = Consumer(ch, q, callbacks=[lambda body, msg: (got.append(body), msg.ack())])
    cons.consume()
    prod = Producer(ch, e)
    for i in range(3):
        prod.publish({'n': i}, routing_key='k')
    for _ in range(3):
        c.drain_events(timeout=3)
    need(got == [{'n': 0}, {'n': 1}, {'n': 2}], 'plain publish/consume of 3 messages via a direct exchange: expected [0,1,2] in order, got %r' % (got,))
    # basic_get on empty queue is None
    qe = uniq('empty'); ch.queue_declare(queue=qe)
    need(ch.basic_get(qe) is None, 'basic_get on an empty queue must return None')
    # reject requeue=True restores
    ex, qq = uniq('ex'), uniq('q')
    topo(ch, qq, {}, ex, 'k')
    publish(ch, ex, 'k', 'r')
    m = get(ch, qq, no_ack=False)
    ch.basic_reject(m.delivery_tag, requeue=True)
    back = get(ch, qq)
    need(back is not None and text(back.body) == 'r', 'reject(requeue=True) must put the message back on its queue')
    # reject requeue=False on queue without DLX drops
    publish(ch, ex, 'k', 's')
    m = get(ch, qq, no_ack=False)
    ch.basic_reject(m.delivery_tag, requeue=False)
    need(get(ch, qq) is None, 'reject(requeue=False) on queue with no DLX must discard the message')
    # unrelated queue arguments untouched
    out = ch.prepare_queue_arguments({'x-foo': 1})
    need(out == {'x-foo': 1}, "prepare_queue_arguments({'x-foo': 1}) without options should return the same arguments, got %r" % (out,))
    out = ch.prepare_queue_arguments({'x-foo': 1}, message_ttl=None, max_length=None, expires=None, max_length_bytes=None, max_priority=None)
    need({k: v for k, v in out.items() if v is not None} == {'x-foo': 1}, 'prepare_queue_arguments with all options None should leave only the given arguments, got %r' % (out,))
    qa = uniq('qa'); ch.queue_declare(queue=qa, arguments={'x-foo': 1})
    # fanout still delivers to all bound queues
    fx, f1, f2 = uniq('fx'), uniq('f1'), uniq('f2')
    ch.exchange_declare(fx, 'fanout')
    for f in (f1, f2):
        ch.queue_declare(queue=f); ch.queue_bind(f, fx, '')
    publish(ch, fx, '', 'fan')
    r1, r2 = get(ch, f1), get(ch, f2)
    need(r1 is not None and r2 is not None and text(r1.body) == 'fan' and text(r2.body) == 'fan', 'fanout publish must still deliver to every bound queue')
    # anonymous exchange: routing key is the queue
    qd = uniq('qd'); ch.queue_declare(queue=qd)
    publish(ch, '', qd, 'anon')
    g = get(ch, qd)
    need(g is not None and text(g.body) == 'anon', 'publish to the default (anonymous) exchange must deliver to the queue named by the routing key')
    # a message without expiration has no expiry stamp
    mm = ch.prepare_message('z')
    need(mm['properties'].get('x-expires-at') is None and not mm['properties'].get('expiration'), 'prepare_message without expiration must not add expiry information')
    # Queue.from_dict old options
    from kombu import Queue as Q
    fq = Q.from_dict('fq', exchange='e', routing_key='r', durable=False, queue_arguments={'x-foo': 1})
    need(fq.name == 'fq' and fq.routing_key == 'r' and fq.durable is False and fq.queue_arguments == {'x-foo': 1}, 'Queue.from_dict with pre-existing options changed behavior')

run(main)
