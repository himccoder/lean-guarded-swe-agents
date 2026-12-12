# R11: non-shift modified printable Kitty shortcuts keep names like alt+shift+a and character None.
from guardlib import fail, one_key

cases = [
    ("\x1b[97:65;4u", "alt+shift+a"),
    ("\x1b[97:65;6u", "ctrl+shift+a"),
    ("\x1b[97;4u", "alt+shift+a"),
    ("\x1b[65;4u", "alt+shift+a"),
    ("\x1b[97;3u", "alt+a"),
    ("\x1b[97;5u", "ctrl+a"),
]
for seq, key in cases:
    ev = one_key(seq)
    if ev.key != key or ev.character is not None:
        fail(f"XTermParser().feed({seq!r}): expected key={key!r} character=None, "
             f"got key={ev.key!r} character={ev.character!r}")
