from lib import *

def main():
    c = conn(); a = c.channel(); b = c.channel()
    prep(a, 'q', sac=True)
    b.queue_declare('q')                       # redeclare without the argument, other channel
    a.queue_declare('q', arguments={})         # redeclare with empty arguments, same channel
    if call(a, 'is_single_active_consumer', 'q') is not True:
        fail("queue 'q' declared with x-single-active-consumer then redeclared without it: is_single_active_consumer('q') expected True")
    g1 = consume(a, 'q', 'A'); g2 = consume(b, 'q', 'B')
    publish(a, 'q', 3); pump(c)
    if (len(g1), len(g2)) != (3, 0):
        fail(f"SAC queue redeclared without the argument, consumers A then B, 3 messages: expected A=3,B=0 (still single active), observed A={len(g1)},B={len(g2)}")
    b.queue_declare('q')                       # redeclare while consumers exist
    if call(b, 'is_single_active_consumer', 'q') is not True or call(b, 'get_active_consumer', 'q') != 'A':
        fail("redeclaring SAC queue 'q' without the argument while consumers exist changed its SAC status or active consumer")
run(main)
