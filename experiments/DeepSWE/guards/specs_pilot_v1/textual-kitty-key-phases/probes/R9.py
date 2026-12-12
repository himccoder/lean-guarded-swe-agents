# R9: shift / alt / ctrl / super / hyper / meta properties agree with the modifiers.
from guardlib import MODIFIER_PROPS, fail, make_key, one_key, prop

def check(ev, ctx, active):
    for name in MODIFIER_PROPS:
        got = prop(ev, name, ctx)
        if got != (name in active):
            fail(f"{ctx}: active modifiers are {sorted(active)} so Key.{name} should be {name in active}, got {got}")

check(make_key("a", "a"), "events.Key('a', 'a')", set())
bits = {"shift": 2, "alt": 3, "ctrl": 5, "super": 9, "hyper": 17, "meta": 33}
for name, value in bits.items():
    seq = f"\x1b[97;{value}u"
    check(one_key(seq), f"Key parsed from {seq!r}", {name})
check(one_key("\x1b[97;64u"), "Key parsed from '\\x1b[97;64u'", set(MODIFIER_PROPS))
check(one_key("\x1b[97;8u"), "Key parsed from '\\x1b[97;8u'", {"shift", "alt", "ctrl"})
