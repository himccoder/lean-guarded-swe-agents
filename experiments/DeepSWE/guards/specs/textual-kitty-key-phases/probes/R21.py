# R21: legacy ESC-prefixed Enter/Space/Backspace/Ctrl+letter events carry metadata that agrees with the public
#      key name; alt+ctrl+a (ESC ^A) reports modifiers ("alt", "ctrl") and base_key "a".
import string
from klib import one, fail, done, get, show, check_attr, MISSING


def split(key):
    parts = key.split("+")
    return tuple(sorted(parts[:-1])), parts[-1]


seq = "\x1b\x01"
ev = one(seq)
if ev is not None:
    check_attr(seq, ev, "modifiers", ("alt", "ctrl"))
    check_attr(seq, ev, "base_key", "a")

# Ctrl+letter: metadata must be populated and agree with the key name (generalises the alt+ctrl+a example).
for letter in string.ascii_lowercase:
    if letter in "ahim":
        continue
    seq = "\x1b" + chr(ord(letter) - 96)
    ev = one(seq)
    if ev is None:
        continue
    mods, bare = split(ev.key)
    m, b = get(ev, "modifiers"), get(ev, "base_key")
    if m != mods or b != bare:
        fail(f"feed({seq!r}) key={ev.key!r}: expected modifiers={mods!r} base_key={bare!r} (agreeing with the key), "
             f"got modifiers={show(m)} base_key={show(b)}")
# Enter / Space / Backspace: if populated, metadata must agree with the key name.
for seq in ("\x1b\r", "\x1b ", "\x1b\x08"):
    ev = one(seq)
    if ev is None:
        continue
    mods, bare = split(ev.key)
    m, b = get(ev, "modifiers"), get(ev, "base_key")
    if m is MISSING or b is MISSING:
        fail(f"feed({seq!r}) key={ev.key!r}: missing modifiers/base_key attributes")
        continue
    if type(m) is not tuple or m not in ((), mods):
        fail(f"feed({seq!r}) key={ev.key!r}: modifiers={show(m)} disagrees with the key name (expected {mods!r})")
    if b not in (None, bare):
        fail(f"feed({seq!r}) key={ev.key!r}: base_key={show(b)} disagrees with the key name (expected {bare!r})")
done("legacy metadata vs key name: ")
