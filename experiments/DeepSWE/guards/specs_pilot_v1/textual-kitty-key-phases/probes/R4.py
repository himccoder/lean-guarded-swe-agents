# R4: phase defaults to "press" (plain construction, legacy input, Kitty events without an event type).
from guardlib import attr, make_key, one_key, fail

for key, char in [("a", "a"), ("ctrl+a", None), ("enter", "\r")]:
    ev = make_key(key, char)
    ph = attr(ev, "phase", f"events.Key({key!r}, {char!r})")
    if ph != "press":
        fail(f"events.Key({key!r}, {char!r}).phase: expected 'press' (the default), got {ph!r}")
for seq in ["a", "\r", "\x1b[A", "\x1b[97u", "\x1b[97;5u", "\x1b[97;1:1u"]:
    ev = one_key(seq)
    ph = attr(ev, "phase", f"Key parsed from {seq!r}")
    if ph != "press":
        fail(f"XTermParser().feed({seq!r}): expected Key.phase 'press', got {ph!r} (key={ev.key!r})")
