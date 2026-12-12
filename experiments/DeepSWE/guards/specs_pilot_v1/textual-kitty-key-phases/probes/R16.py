# R16 (ambiguous; recommended reading): legacy ESC-prefixed Enter/Space/Backspace/Ctrl+letter keep their
# existing names with the alt modifier added: alt+enter, alt+space, alt+backspace, alt+ctrl+<letter>.
from guardlib import fail, one_key

cases = [
    ("\x1b\r", "alt+enter"),
    ("\x1b ", "alt+space"),
    ("\x1b\x08", "alt+backspace"),
    ("\x1b\x01", "alt+ctrl+a"),
    ("\x1b\x1a", "alt+ctrl+z"),
]
for seq, key in cases:
    ev = one_key(seq)
    if ev.key != key:
        fail(f"XTermParser().feed({seq!r}) (legacy ESC-prefixed fallback): expected key {key!r}, got {ev.key!r}")
