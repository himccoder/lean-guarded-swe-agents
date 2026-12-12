from lib import *
from kombu.transport.virtual.base import BrokerState


def main():
    s = BrokerState()
    need(isinstance(getattr(s, 'queue_properties', None), dict),
         'BrokerState has no `queue_properties` dict attribute')
    need(s.queue_properties_get('nope') == {}, "queue_properties_get('nope') should be {} for unset queue, got %r" % (s.queue_properties_get('nope'),))
    s.queue_properties_set('q', max_length=3, dead_letter_exchange='d')
    got = s.queue_properties_get('q')
    need(got == {'max_length': 3, 'dead_letter_exchange': 'd'}, "queue_properties_set('q', max_length=3, dead_letter_exchange='d') then get returned %r" % (got,))
    s.queue_properties_delete('q')
    need(s.queue_properties_get('q') == {}, 'after queue_properties_delete the properties should be {}, got %r' % (s.queue_properties_get('q'),))
    s.queue_properties_set('a', x=1)
    s.queue_properties_set('b', y=2)
    s.clear()
    need(s.queue_properties_get('a') == {} and s.queue_properties_get('b') == {}, 'BrokerState.clear() must clear all queue properties')
    s.binding_declare('q', 'ex', 'rk', None)
    s.queue_properties_set('q', max_length=3)
    s.queue_bindings_delete('q')
    need(s.queue_properties_get('q') == {}, 'queue_bindings_delete(queue) must also delete the queue properties, still have %r' % (s.queue_properties_get('q'),))
    # redeclare replaces (not merges)
    c, ch = channel()
    q = uniq('r1')
    ch.queue_declare(queue=q, arguments={'x-dead-letter-exchange': 'dlx', 'x-max-length': 5})
    p1 = ch.get_queue_properties(q)
    need(p1.get('dead_letter_exchange') == 'dlx' and p1.get('max_length') == 5, 'after declare with x-dead-letter-exchange=dlx, x-max-length=5 get_queue_properties gave %r' % (p1,))
    ch.queue_declare(queue=q, arguments={'x-message-ttl': 1000})
    p2 = ch.get_queue_properties(q)
    need('dead_letter_exchange' not in p2 and 'max_length' not in p2 and 'message_ttl' in p2, 'redeclaring a queue must replace its properties (not merge); after redeclare with only x-message-ttl got %r' % (p2,))

run(main)
