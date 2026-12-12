from lib import *

def main():
    c = conn(); a = c.channel(); b = c.channel()
    # 1. no prefetch limit: highest priority consumer gets everything (regardless of registration/channel order)
    prep(a, 'q0')
    lo = consume(b, 'q0', 'LO0', prio=0); hi = consume(a, 'q0', 'HI0', prio=5)
    publish(a, 'q0', 3); pump(c)
    if (len(hi), len(lo)) != (3, 0):
        fail(f"non-SAC queue 'q0': consumer HI0 (x-priority 5) and LO0 (0) on different channels, 3 messages: expected HI0=3,LO0=0, observed HI0={len(hi)},LO0={len(lo)}")
    # 2. prefetch full -> next priority level
    prep(a, 'q1')
    hi1 = consume(a, 'q1', 'HI1', prio=5, no_ack=False); lo1 = consume(b, 'q1', 'LO1', prio=0)
    a.basic_qos(0, 2, False)
    publish(a, 'q1', 5); pump(c)
    if (len(hi1), len(lo1)) != (2, 3):
        fail(f"non-SAC queue 'q1': HI1 (priority 5, no_ack=False, channel prefetch_count=2) and LO1 (priority 0); 5 messages, no acks: expected HI1=2,LO1=3, observed HI1={len(hi1)},LO1={len(lo1)}")
    for m in list(hi1):
        a.basic_ack(m.delivery_tag)
    publish(a, 'q1', 2); pump(c)
    if (len(hi1), len(lo1)) != (4, 3):
        fail(f"after acking HI1's 2 messages its channel can consume again: 2 more messages expected to go to HI1 (total 4, LO1 stays 3), observed HI1={len(hi1)},LO1={len(lo1)}")
    for m in list(hi1):
        a.basic_ack(m.delivery_tag)   # free channel a's prefetch window for the next part
    # 3. cancelling one of two consumers on a non-SAC queue leaves the other receiving
    prep(a, 'q3'); prep(a, 'q4')
    x = consume(a, 'q3', 'X', prio=5); y = consume(b, 'q3', 'Y', prio=0)
    a.basic_cancel('X')
    publish(a, 'q3', 2); pump(c)
    if (len(x), len(y)) != (0, 2):
        fail(f"non-SAC queue 'q3': highest-priority X cancelled, Y remains; 2 messages: expected Y=2, observed X={len(x)},Y={len(y)}")
    x4 = consume(a, 'q4', 'X4', prio=5); y4 = consume(b, 'q4', 'Y4', prio=0)
    b.basic_cancel('Y4')
    publish(a, 'q4', 2); pump(c)
    if (len(x4), len(y4)) != (2, 0):
        fail(f"non-SAC queue 'q4': lower-priority Y4 cancelled, X4 remains; 2 messages: expected X4=2, observed X4={len(x4)},Y4={len(y4)}")
run(main)
