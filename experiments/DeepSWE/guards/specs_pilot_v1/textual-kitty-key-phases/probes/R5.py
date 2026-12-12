# R5: Kitty CSI-u event types 1/2/3 -> phase press/repeat/release, same key name.
from guardlib import attr, fail, one_key

cases = [
    ("\x1b[97;1:1u", "a", "press"),
    ("\x1b[97;1:2u", "a", "repeat"),
    ("\x1b[97;1:3u", "a", "release"),
    ("\x1b[97;5:2u", "ctrl+a", "repeat"),
    ("\x1b[97;5:3u", "ctrl+a", "release"),
]
for seq, key, phase in cases:
    ev = one_key(seq)
    ph = attr(ev, "phase", f"Key parsed from {seq!r}")
    if ev.key != key or ph != phase:
        fail(f"XTermParser().feed({seq!r}) (Kitty event type in the modifiers field): expected key={key!r} "
             f"phase={phase!r}, got key={ev.key!r} phase={ph!r}")
