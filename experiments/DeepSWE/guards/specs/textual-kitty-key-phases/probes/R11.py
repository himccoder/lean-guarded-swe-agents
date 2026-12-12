# R11: base_key is the Textual name of the unshifted (primary) key code, in every form and phase.
from klib import one, done, check_attr, check_in

STRICT = [
    ("\x1b[97u", "a"), ("\x1b[97;5u", "a"), ("\x1b[97;4u", "a"), ("\x1b[97:65;4u", "a"), ("\x1b[97;1:3u", "a"),
    ("\x1b[97;1;97u", "a"), ("\x1b[97;;97u", "a"), ("\x1b[120;7u", "x"), ("\x1b[97;5:2u", "a"),
    ("\x1b[61:43;6u", "equals_sign"), ("\x1b[61;5u", "equals_sign"), ("\x1b[49:33;6u", "1"),
    ("\x1b[1092::97;5u", "ф"), ("\x1b[32;3u", "space"),
]
for seq, base in STRICT:
    ev = one(seq)
    if ev is not None:
        check_attr(seq, ev, "base_key", base)
# Functional keys: the text does not say whether base_key is filled; if filled it must be the plain key name.
LOOSE = [("\x1b[13;3u", "enter"), ("\x1b[1;5A", "up"), ("\x1b[15;5~", "f5"), ("\x1b[127;3u", "backspace")]
for seq, base in LOOSE:
    ev = one(seq)
    if ev is not None:
        check_in(seq, ev, "base_key", {base, None})
done("Kitty base_key: ")
