# R6: modifiers is a sorted (alphabetical) tuple of the Kitty modifier names present in the sequence.
from klib import one, done, check_attr

ALL6 = ("alt", "ctrl", "hyper", "meta", "shift", "super")
CASES = [
    ("\x1b[97u", ()), ("\x1b[97;1u", ()), ("\x1b[97;5u", ("ctrl",)), ("\x1b[97;3u", ("alt",)),
    ("\x1b[97;4u", ("alt", "shift")), ("\x1b[120;7u", ("alt", "ctrl")), ("\x1b[97;8u", ("alt", "ctrl", "shift")),
    ("\x1b[97;9u", ("super",)), ("\x1b[97;17u", ("hyper",)), ("\x1b[97;33u", ("meta",)),
    ("\x1b[97;64u", ALL6), ("\x1b[97;10u", ("shift", "super")), ("\x1b[97;6u", ("ctrl", "shift")),
    ("\x1b[13u", ()), ("\x1b[13;3u", ("alt",)), ("\x1b[1;6A", ("ctrl", "shift")), ("\x1b[1;2A", ("shift",)),
    ("\x1b[15;3~", ("alt",)), ("\x1b[3;6~", ("ctrl", "shift")),
    ("\x1b[97;5:3u", ("ctrl",)), ("\x1b[13;3:2u", ("alt",)), ("\x1b[1;6:3A", ("ctrl", "shift")),
    ("\x1b[97:65;4u", ("alt", "shift")), ("\x1b[61:43;6u", ("ctrl", "shift")), ("\x1b[97;1;97u", ()),
]
for seq, mods in CASES:
    ev = one(seq)
    if ev is not None:
        check_attr(seq, ev, "modifiers", mods)
done("modifiers sorted tuple: ")
