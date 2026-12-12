# R23: existing legacy (non-Kitty) key parsing is preserved.
from guardlib import fail, one_key, parse

cases = [
    ("a", "a", "a"),
    ("A", "A", "A"),
    ("1", "1", "1"),
    (" ", "space", " "),
    ("\r", "enter", None),
    ("\t", "tab", None),
    ("\x7f", "backspace", None),
    ("\x08", "backspace", None),
    ("\x01", "ctrl+a", None),
    ("\x1a", "ctrl+z", None),
    ("\x1ba", "alt+a", None),
    ("\x1bA", "alt+shift+a", None),
    ("\x1b[A", "up", None),
    ("\x1b[1;2A", "shift+up", None),
    ("\x1b[8~", "end", None),
    ("\x1b[13~", "f3", None),
    ("\x1bOP", "f1", None),
    ("\x1b[Z", "shift+tab", None),
]
for seq, key, char in cases:
    ev = one_key(seq)
    if ev.key != key or (char is not None and ev.character != char):
        exp = f"key={key!r}" + (f" character={char!r}" if char is not None else "")
        fail(f"XTermParser().feed({seq!r}): expected {exp} (as before the change), "
             f"got key={ev.key!r} character={ev.character!r}")
evs = parse("abc\x1b[13~123")
if [e.key for e in evs] != ["a", "b", "c", "f3", "1", "2", "3"]:
    fail(f"XTermParser().feed('abc\\x1b[13~123'): expected keys a,b,c,f3,1,2,3, got {[getattr(e, 'key', e) for e in evs]}")
evs = parse("\x1b")
if [getattr(e, "key", None) for e in evs] != ["escape"]:
    fail(f"XTermParser().feed('\\x1b') then EOF: expected a single escape key, got {[getattr(e, 'key', e) for e in evs]}")
