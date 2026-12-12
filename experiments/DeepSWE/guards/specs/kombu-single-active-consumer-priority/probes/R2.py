from lib import *

def main():
    c = conn(); a = c.channel(); b = c.channel()
    # --- cancel chain: A(5) active, B(1), C(3), D(3) standby; promotion order C, D, B
    prep(a, 'q', sac=True)
    gs = {}
    for tag, pr, ch in (('A', 5, a), ('B', 1, b), ('C', 3, a), ('D', 3, b)):
        gs[tag] = consume(ch, 'q', tag, prio=pr)
    chans = {'A': a, 'B': b, 'C': a, 'D': b}
    expected_chain = ['C', 'D', 'B']
    cancelled = 'A'
    for nxt in expected_chain:
        chans[cancelled].basic_cancel(cancelled)
        act = call(a, 'get_active_consumer', 'q')
        if act != nxt:
            fail(f"SAC queue 'q' consumers A(x-priority 5, active), B(1), C(3), D(3, registered after C): after basic_cancel({cancelled!r}) "
                 f"expected active {nxt!r} (highest-priority standby, registration order on ties), got {act!r}")
        before = len(gs[nxt])
        publish(a, 'q', 2); pump(c)
        if len(gs[nxt]) - before != 2:
            fail(f"after promoting {nxt!r} on SAC queue 'q', 2 published messages should be delivered to it; it received {len(gs[nxt]) - before}")
        cancelled = nxt
    # --- channel close promotes the highest-priority standby
    prep(a, 'r', sac=True)
    x = consume(a, 'r', 'X', prio=5); y = consume(b, 'r', 'Y', prio=1); z = consume(b, 'r', 'Z', prio=3)
    a.close()
    act = call(b, 'get_active_consumer', 'r')
    if act != 'Z':
        fail(f"SAC queue 'r': active X (priority 5) on channel a, standbys Y(1), Z(3) on channel b; after a.close() expected active 'Z', got {act!r}")
    publish(b, 'r', 2); pump(c)
    if (len(x), len(y), len(z)) != (0, 0, 2):
        fail(f"after closing the active consumer's channel, 2 messages published: expected X=0,Y=0,Z=2, observed X={len(x)},Y={len(y)},Z={len(z)}")
run(main)
