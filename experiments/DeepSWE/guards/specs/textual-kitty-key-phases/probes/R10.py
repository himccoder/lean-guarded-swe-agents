# R10: non-shift modified printable shortcuts keep names like "alt+shift+a" with character=None
#      (also with alternate-key / associated-text fields and repeat/release event types).
from klib import one, fail, done, check_attr

CASES = [
    ("\x1b[97;4u", "alt+shift+a"), ("\x1b[65;4u", "alt+shift+a"), ("\x1b[97:65;4u", "alt+shift+a"),
    ("\x1b[97:65;4;65u", "alt+shift+a"), ("\x1b[97:65:97;4u", "alt+shift+a"), ("\x1b[97:65;4:2u", "alt+shift+a"),
    ("\x1b[97;3u", "alt+a"), ("\x1b[97;3;97u", "alt+a"), ("\x1b[97;5u", "ctrl+a"), ("\x1b[97;5:3u", "ctrl+a"),
    ("\x1b[97:65;6u", "ctrl+shift+a"), ("\x1b[120;7u", "alt+ctrl+x"), ("\x1b[97;9u", "super+a"),
    ("\x1b[49:33;4u", "alt+shift+1"),
]
for seq, key in CASES:
    ev = one(seq)
    if ev is None:
        continue
    if ev.key != key:
        fail(f"feed({seq!r}): expected key={key!r}, got key={ev.key!r}")
    check_attr(seq, ev, "character", None)
done("non-shift modified printable shortcuts: ")
