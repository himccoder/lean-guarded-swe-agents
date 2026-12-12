# R1: events.Key exposes stored (non-property) fields phase, modifiers, base_key, shifted_key, base_layout_key.
from klib import events, one, fail, done, get, show, is_property, MISSING

FIELDS = ("phase", "modifiers", "base_key", "shifted_key", "base_layout_key")
Key = events.Key
for name in FIELDS:
    if is_property(Key, name):
        fail(f"events.Key.{name} is a @property; the task asks for a stored field (instance attribute)")

samples = []
try:
    samples.append(("Key('a', 'a')", Key("a", "a")))
    samples.append(("Key('ctrl+a', None)", Key("ctrl+a", None)))
except Exception as exc:
    fail(f"constructing events.Key(key, character) raised {exc!r}")
for seq in ("\x1b[97;5u", "a", "\x1b[13u"):
    ev = one(seq)
    if ev is not None:
        samples.append((f"XTermParser().feed({seq!r})[0]", ev))

for label, ev in samples:
    missing = [n for n in FIELDS if get(ev, n) is MISSING]
    if missing:
        fail(f"{label}: missing attribute(s) {missing} on events.Key")
done("events.Key stored fields: ")
