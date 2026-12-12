from lib import *
from kombu import Queue, Exchange


def main():
    plain = Queue('p', Exchange('e'), routing_key='rk')
    need(val(plain.has_dead_letter_exchange) is False, 'Queue without any DLX: has_dead_letter_exchange should be False, got %r' % (val(plain.has_dead_letter_exchange),))
    need(val(plain.effective_message_ttl) is None, 'Queue without TTL: effective_message_ttl should be None, got %r' % (val(plain.effective_message_ttl),))
    q = Queue.from_dict('fd', exchange='ex', routing_key='rk', dead_letter_exchange='dlx', dead_letter_routing_key='dk')
    need(q.dead_letter_exchange == 'dlx' and q.dead_letter_routing_key == 'dk', 'Queue.from_dict(dead_letter_exchange=dlx, dead_letter_routing_key=dk) gave attrs %r / %r' % (getattr(q, 'dead_letter_exchange', 'MISSING'), getattr(q, 'dead_letter_routing_key', 'MISSING')))
    need(val(q.has_dead_letter_exchange) is True, 'has_dead_letter_exchange should be True when attribute set')
    need(val(q.effective_dead_letter_exchange) == 'dlx', 'effective_dead_letter_exchange with attribute dlx got %r' % (val(q.effective_dead_letter_exchange),))
    need(val(q.effective_dead_letter_routing_key) == 'dk', 'effective_dead_letter_routing_key with attribute dk got %r' % (val(q.effective_dead_letter_routing_key),))
    a = Queue('a', Exchange('e'), routing_key='own-rk', queue_arguments={'x-dead-letter-exchange': 'dlx2'})
    need(val(a.has_dead_letter_exchange) is True, "has_dead_letter_exchange should be True when queue_arguments['x-dead-letter-exchange'] is set")
    need(val(a.effective_dead_letter_exchange) == 'dlx2', 'effective_dead_letter_exchange from queue_arguments got %r, expected dlx2' % (val(a.effective_dead_letter_exchange),))
    need(val(a.effective_dead_letter_routing_key) == 'own-rk', "effective_dead_letter_routing_key must fall back to the queue's routing_key 'own-rk', got %r" % (val(a.effective_dead_letter_routing_key),))
    b = Queue('b', Exchange('e'), routing_key='own-rk', queue_arguments={'x-dead-letter-exchange': 'd3', 'x-dead-letter-routing-key': 'argk'})
    need(val(b.effective_dead_letter_routing_key) == 'argk', "effective_dead_letter_routing_key with queue_arguments x-dead-letter-routing-key=argk got %r" % (val(b.effective_dead_letter_routing_key),))
    t = Queue('t', queue_arguments={'x-message-ttl': 1500})
    need(val(t.effective_message_ttl) == 1.5, "effective_message_ttl for x-message-ttl=1500 (ms) should be 1.5 (seconds), got %r" % (val(t.effective_message_ttl),))
    t2 = Queue('t2', message_ttl=2)
    need(val(t2.effective_message_ttl) == 2, "effective_message_ttl for message_ttl=2 (seconds) should be 2, got %r" % (val(t2.effective_message_ttl),))
    w = Queue.with_dead_letter('w', 'dlx-w')
    need(isinstance(w, Queue) and w.name == 'w' and w.dead_letter_exchange == 'dlx-w' and w.dead_letter_routing_key is None, "Queue.with_dead_letter('w','dlx-w') should return a Queue named w with dead_letter_exchange='dlx-w' and dead_letter_routing_key None")
    w2 = Queue.with_dead_letter('w2', 'dlx-w', 'drk', routing_key='r', durable=False)
    need(w2.dead_letter_routing_key == 'drk' and w2.routing_key == 'r' and w2.durable is False, 'Queue.with_dead_letter(name, dlx, drk, routing_key=r, durable=False) must pass **kwargs to Queue; got drk=%r routing_key=%r durable=%r' % (w2.dead_letter_routing_key, w2.routing_key, w2.durable))

run(main)
