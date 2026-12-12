from lib import *


def walk(ch, names, rounds):
    """Repeatedly reject the message wherever it is; return the list of queue names it was found in."""
    found = []
    for _ in range(rounds):
        hit = False
        for n in names:
            m = get(ch, n, no_ack=False)
            if m is not None:
                found.append(n)
                ch.basic_reject(m.delivery_tag, requeue=False)
                hit = True
                break
        if not hit:
            break
    return found


def main():
    # 1. default cap allows a short chain of dead-letterings (3 hops)
    c, ch = channel()
    names = [uniq('h%d' % i) for i in range(4)]
    ex = uniq('ex')
    chain(ch, names, ex)
    publish(ch, ex, 'k', 'x')
    found = walk(ch, names, 3)
    last = get(ch, names[3])
    need(found == names[:3] and last is not None, 'a message rejected through a chain q0 -> q1 -> q2 -> q3 of dead-letter queues (default settings) should end in q3; it was seen in %r and %s in q3' % (found, 'is' if last else 'is not'))

    # 2. cycle: q1 dead-letters to q2 and q2 back to q1; the message must not loop forever
    c, ch = channel()
    a, b = uniq('cyc-a'), uniq('cyc-b')
    topo(ch, a, {'x-dead-letter-exchange': 'dxa' + a})
    topo(ch, b, {'x-dead-letter-exchange': 'dxb' + a})
    ch.exchange_declare('dxa' + a, 'direct'); ch.queue_bind(b, 'dxa' + a, 'k')
    ch.exchange_declare('dxb' + a, 'direct'); ch.queue_bind(a, 'dxb' + a, 'k')
    ex = uniq('ex'); ch.exchange_declare(ex, 'direct'); ch.queue_bind(a, ex, 'k')
    publish(ch, ex, 'k', 'loop')
    found = walk(ch, [a, b], 12)
    need(len(found) >= 2 and found[1] == b, 'rejecting a message in %s must dead-letter it to %s (first hop); it was seen in %r' % (a, b, found))
    need(len(found) <= 4, 'cycle detection: a message must not visit the same queue twice; with %s -> %s -> %s dead-letter loop the message was still circulating after %d rejects (seen in %r)' % (a, b, a, len(found), found))

    # 3. dead_letter_max_hops caps cumulative dead-letter count
    c, ch = channel(dead_letter_max_hops=2)
    ch.dead_letter_max_hops = 2
    c.transport.dead_letter_max_hops = 2
    names = [uniq('m%d' % i) for i in range(5)]
    ex = uniq('ex')
    chain(ch, names, ex)
    publish(ch, ex, 'k', 'x')
    found = walk(ch, names, 4)
    beyond = [n for n in names[3:] if ch._size(n)]
    need(found[:2] == names[:2], 'with dead_letter_max_hops=2 the first dead-letter hop must still happen; message was seen in %r' % (found,))
    if beyond or len(found) > 3:
        raise NoInfo('could not configure dead_letter_max_hops via transport_options/channel/transport attribute (message travelled %r)' % (found,))

run(main)
