from lib import *

def main():
    c = conn(); a = c.channel(); b = c.channel()
    prep(a, 'q', sac=True)
    fired = {'A': [], 'B': [], 'D': [], 'C': []}
    ga = consume(a, 'q', 'A', prio=0, on_cancel=fired['A'].append)
    gb = consume(b, 'q', 'B', prio=5, on_cancel=fired['B'].append)
    if fired['A'] != ['A']:
        fail(f"SAC queue: B (priority 5) registered while A (priority 0) is active: A's on_cancel expected to fire once with 'A', got calls {fired['A']}")
    if call(a, 'get_active_consumer', 'q') != 'B':
        fail(f"higher-priority consumer B registered on SAC queue: expected active 'B', got {call(a, 'get_active_consumer', 'q')!r}")
    publish(a, 'q', 2); pump(c)
    if (len(ga), len(gb)) != (0, 2):
        fail(f"after A was demoted by higher-priority B, 2 messages: expected A=0,B=2, observed A={len(ga)},B={len(gb)}")
    gc = consume(a, 'q', 'C', prio=5, on_cancel=fired['C'].append)
    if fired['B'] or call(a, 'get_active_consumer', 'q') != 'B':
        fail(f"equal-priority newcomer C (5) registered while B (5) is active: B must stay active and not be notified; active={call(a, 'get_active_consumer', 'q')!r}, B on_cancel calls={fired['B']}")
    publish(a, 'q', 2); pump(c)
    if (len(gb), len(gc)) != (4, 0):
        fail(f"after equal-priority newcomer C, 2 more messages: expected B total 4 and C 0, observed B={len(gb)},C={len(gc)}")
    gd = consume(b, 'q', 'D', prio=7, on_cancel=fired['D'].append)
    if fired['B'] != ['B'] or call(a, 'get_active_consumer', 'q') != 'D':
        fail(f"D (priority 7) registered while B (5) active: expected B's on_cancel called once with 'B' and active 'D'; B calls={fired['B']}, active={call(a, 'get_active_consumer', 'q')!r}")
    publish(a, 'q', 1); pump(c)
    if len(gd) != 1:
        fail(f"message published after D took over the SAC queue should go to D; D received {len(gd)}")
run(main)
