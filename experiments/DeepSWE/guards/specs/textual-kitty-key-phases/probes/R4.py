# R4: the event type does not change the public key name (repeat/release keep the press name).
from klib import one, fail, done

CASES = [
    ("\x1b[97;1:2u", "a"), ("\x1b[97;1:3u", "a"), ("\x1b[97;5:3u", "ctrl+a"), ("\x1b[97;5:2u", "ctrl+a"),
    ("\x1b[120;7:3u", "alt+ctrl+x"), ("\x1b[97;4:3u", "alt+shift+a"),
    ("\x1b[13;1:3u", "enter"), ("\x1b[13;3:2u", "alt+enter"), ("\x1b[27;1:3u", "escape"),
    ("\x1b[127;1:2u", "backspace"), ("\x1b[9;1:3u", "tab"), ("\x1b[32;1:3u", "space"),
    ("\x1b[1;1:3A", "up"), ("\x1b[1;5:2D", "ctrl+left"), ("\x1b[15;1:3~", "f5"),
    ("\x1b[3;5:2~", "ctrl+delete"), ("\x1b[1;1:3P", "f1"),
]
for seq, key in CASES:
    ev = one(seq)
    if ev is not None and ev.key != key:
        fail(f"feed({seq!r}): expected key={key!r} (same as the press event), got key={ev.key!r}")
done("phase must not alter key names: ")
