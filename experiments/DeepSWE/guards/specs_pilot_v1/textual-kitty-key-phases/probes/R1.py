# R1: events.Key exposes phase, modifiers, base_key, shifted_key, base_layout_key.
from guardlib import FIELDS, attr, make_key, one_key

ev = make_key("a", "a")
for name in FIELDS:
    attr(ev, name, "events.Key('a', 'a')")
for seq in ["a", "\x1b[97u", "\x1b[97;5u", "\x1b\r"]:
    ev = one_key(seq)
    for name in FIELDS:
        attr(ev, name, f"Key parsed from {seq!r}")
