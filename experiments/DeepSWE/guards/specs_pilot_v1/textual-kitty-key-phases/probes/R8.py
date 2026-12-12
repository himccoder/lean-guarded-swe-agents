# R8: is_press / is_repeat / is_release properties agree with phase.
from guardlib import PHASE_PROPS, fail, make_key, one_key, prop

def check(ev, ctx, phase):
    for ph, name in PHASE_PROPS.items():
        got = prop(ev, name, ctx)
        if got != (ph == phase):
            fail(f"{ctx}: phase is {phase!r} so Key.{name} should be {ph == phase}, got {got}")

check(make_key("a", "a"), "events.Key('a', 'a')", "press")
for seq, phase in [("\x1b[97;1:1u", "press"), ("\x1b[97;1:2u", "repeat"), ("\x1b[97;1:3u", "release"),
                   ("\x1b[1;1:3A", "release")]:
    check(one_key(seq), f"Key parsed from {seq!r}", phase)
