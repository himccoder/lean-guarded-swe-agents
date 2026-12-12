# R24: existing Kitty press-event key names (no event type, no alternates) are preserved.
from guardlib import fail, one_key

cases = [
    ("\x1b[97u", "a"),
    ("\x1b[97;3u", "alt+a"),
    ("\x1b[97;5u", "ctrl+a"),
    ("\x1b[97;7u", "alt+ctrl+a"),
    ("\x1b[120;7u", "alt+ctrl+x"),
    ("\x1b[65;4u", "alt+shift+a"),
    ("\x1b[97;4u", "alt+shift+a"),
    ("\x1b[97;64u", "alt+ctrl+hyper+meta+shift+super+a"),
    ("\x1b[13u", "enter"),
    ("\x1b[13;3u", "alt+enter"),
    ("\x1b[32;3u", "alt+space"),
    ("\x1b[127;3u", "alt+backspace"),
    ("\x1b[27u", "escape"),
    ("\x1b[9;5u", "ctrl+tab"),
    ("\x1b[1;5A", "ctrl+up"),
    ("\x1b[3;5~", "ctrl+delete"),
    ("\x1b[1;2P", "shift+f1"),
]
for seq, key in cases:
    ev = one_key(seq)
    if ev.key != key:
        fail(f"XTermParser().feed({seq!r}) (Kitty press event): expected key {key!r} as before the change, got {ev.key!r}")
