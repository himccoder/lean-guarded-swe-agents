# R6: event types also apply to Kitty functional-key forms (CSI 1;mods:type A, CSI n;mods:type ~, CSI 13;..u).
from guardlib import attr, fail, one_key

cases = [
    ("\x1b[1;1:3A", "up", "release"),
    ("\x1b[1;5:2A", "ctrl+up", "repeat"),
    ("\x1b[3;1:2~", "delete", "repeat"),
    ("\x1b[13;1:3u", "enter", "release"),
]
for seq, key, phase in cases:
    ev = one_key(seq)
    ph = attr(ev, "phase", f"Key parsed from {seq!r}")
    if ev.key != key or ph != phase:
        fail(f"XTermParser().feed({seq!r}) (Kitty functional key with event type): expected key={key!r} "
             f"phase={phase!r}, got key={ev.key!r} phase={ph!r}")
