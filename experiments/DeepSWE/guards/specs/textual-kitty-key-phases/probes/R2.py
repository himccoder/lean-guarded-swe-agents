# R2: phase defaults to "press" (constructed keys, legacy keys, Kitty keys without an event-type sub-field).
from klib import events, one, fail, done, check_attr

try:
    for args in (("a", "a"), ("ctrl+a", None), ("enter", "\r")):
        ev = events.Key(*args)
        v = getattr(ev, "phase", "<missing attribute>")
        if v != "press":
            fail(f"events.Key{args!r}.phase: expected 'press', got {v!r}")
except Exception as exc:
    fail(f"constructing events.Key(key, character) raised {exc!r}")

SEQS = [
    "a", "A", "\r", " ", "\x01", "\x1ba", "\x1b[A", "\x1b[3~", "\x1bOP",  # legacy
    "\x1b[97u", "\x1b[97;5u", "\x1b[97;2u", "\x1b[13u", "\x1b[13;3u", "\x1b[1;5A", "\x1b[15~", "\x1b[15;5~",
    "\x1b[97:65;2u", "\x1b[97;1;97u", "\x1b[61:43;6u",  # Kitty without event type
]
for seq in SEQS:
    ev = one(seq)
    if ev is not None:
        check_attr(seq, ev, "phase", "press")
done("phase default 'press': ")
