from lib import *
from kombu import Queue, Exchange


def main():
    c, ch = channel()
    out = ch.prepare_queue_arguments({'x-foo': 'bar'}, dead_letter_exchange='dlx', dead_letter_routing_key='k', message_ttl=1.5, max_length=5, max_length_bytes=1000, expires=30, max_priority=3)
    exp = {'x-dead-letter-exchange': 'dlx', 'x-dead-letter-routing-key': 'k', 'x-message-ttl': 1500, 'x-max-length': 5, 'x-max-length-bytes': 1000, 'x-expires': 30000, 'x-max-priority': 3, 'x-foo': 'bar'}
    bad = {k: out.get(k) for k in exp if out.get(k) != exp[k]}
    need(not bad, 'prepare_queue_arguments(...) wrong values (key: observed) %r; expected %r' % (bad, {k: exp[k] for k in bad}))
    out2 = ch.prepare_queue_arguments({}, message_ttl=None, expires=None)
    need(out2.get('x-message-ttl') is None and out2.get('x-expires') is None, 'prepare_queue_arguments with None values must not set x-* keys, got %r' % (out2,))
    q = uniq('r3')
    args = {'x-dead-letter-exchange': 'dlx', 'x-dead-letter-routing-key': 'k', 'x-max-length': 5, 'x-message-ttl': 1500}
    ch.queue_declare(queue=q, arguments=dict(args))
    props = ch.get_queue_properties(q)
    need(props.get('dead_letter_exchange') == 'dlx' and props.get('dead_letter_routing_key') == 'k' and props.get('max_length') == 5 and 'message_ttl' in props, 'get_queue_properties after declare with %r gave %r (expected short names dead_letter_exchange, dead_letter_routing_key, max_length, message_ttl)' % (args, props))
    need(ch.state.queue_properties_get(q) == props, 'declare must store properties via BrokerState.queue_properties_set; state has %r, channel says %r' % (ch.state.queue_properties_get(q), props))
    back = ch.queue_properties_for_declare(q)
    bad = {k: back.get(k) for k in args if back.get(k) != args[k]}
    need(not bad, 'queue_properties_for_declare(%r) should reconstruct the x-* arguments %r; mismatches (observed) %r' % (q, args, bad))
    # through the Queue entity (kwargs-based path)
    q2 = uniq('r3q')
    Queue(q2, Exchange('r3ex'), routing_key='k', message_ttl=2, max_length=3, queue_arguments={'x-dead-letter-exchange': 'dd'}).bind(ch).declare()
    p = ch.get_queue_properties(q2)
    need(p.get('max_length') == 3 and p.get('dead_letter_exchange') == 'dd' and 'message_ttl' in p, 'declaring Queue(message_ttl=2, max_length=3, queue_arguments={x-dead-letter-exchange: dd}) gave properties %r' % (p,))

run(main)
