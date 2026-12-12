from lib import *

def main():
    c = conn(); a = c.channel(); b = c.channel()
    prep(a, 'q', sac=True); prep(a, 'n')
    ga = consume(a, 'q', 'A'); gb = consume(b, 'q', 'B')
    consume(a, 'n', 'N1'); consume(b, 'n', 'N2')
    r = call(a, 'promote_consumer', 'q', 'B')
    if r is not True or call(a, 'get_active_consumer', 'q') != 'B':
        fail(f"promote_consumer('q','B') on SAC queue with standby B: expected True and active 'B', got {r!r} / active {call(a, 'get_active_consumer', 'q')!r}")
    publish(a, 'q', 2); pump(c)
    if (len(ga), len(gb)) != (0, 2):
        fail(f"after promote_consumer('q','B'), 2 messages: expected A=0,B=2, observed A={len(ga)},B={len(gb)}")
    r = call(a, 'promote_consumer', 'q', 'B')
    if r is not False or call(a, 'get_active_consumer', 'q') != 'B':
        fail(f"promote_consumer('q','B') when B is already active: expected False (and B stays active), got {r!r}")
    r = call(a, 'promote_consumer', 'q', 'A')
    if r is not True or call(a, 'get_active_consumer', 'q') != 'A':
        fail(f"promote_consumer('q','A') back to standby A: expected True and active 'A', got {r!r}")
    publish(a, 'q', 1); pump(c)
    if len(ga) != 1:
        fail(f"after promoting A again, 1 message should reach A; A received {len(ga)}")
    r = call(a, 'promote_consumer', 'n', 'N2')
    if r is not False:
        fail(f"promote_consumer on a non-SAC queue: expected False, got {r!r}")
run(main)
