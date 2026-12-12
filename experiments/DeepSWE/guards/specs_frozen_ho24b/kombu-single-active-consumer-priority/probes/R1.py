from lib import *

def main():
    c = conn(); a = c.channel(); b = c.channel()
    # q1: first consumer on channel a, standbys on channel b and on the same channel a
    prep(a, 'q1', sac=True)
    g1 = consume(a, 'q1', 'A1'); g2 = consume(b, 'q1', 'B1'); g3 = consume(a, 'q1', 'C1')
    publish(a, 'q1', 4); pump(c)
    if (len(g1), len(g2), len(g3)) != (4, 0, 0):
        fail("SAC queue 'q1', 3 equal-priority consumers registered A1 (ch a), B1 (ch b), C1 (ch a); 4 messages published: "
             f"expected A1=4,B1=0,C1=0, observed A1={len(g1)},B1={len(g2)},C1={len(g3)}")
    # q2: first consumer on channel b
    prep(a, 'q2', sac=True)
    h1 = consume(b, 'q2', 'B2'); h2 = consume(a, 'q2', 'A2')
    publish(a, 'q2', 3); pump(c)
    if (len(h1), len(h2)) != (3, 0):
        fail(f"SAC queue 'q2', B2 (ch b) registered first then A2 (ch a); 3 messages: expected B2=3,A2=0, observed B2={len(h1)},A2={len(h2)}")
run(main)
