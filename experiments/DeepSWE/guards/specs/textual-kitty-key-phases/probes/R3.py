# R3: Kitty event-type sub-field (modifiers:event-type) maps 1->press, 2->repeat, 3->release, for every key form.
from klib import one, done, check_attr

CASES = [
    ("\x1b[97;1:1u", "press"), ("\x1b[97;1:2u", "repeat"), ("\x1b[97;1:3u", "release"),
    ("\x1b[97;5:2u", "repeat"), ("\x1b[97;5:3u", "release"), ("\x1b[120;7:3u", "release"),
    ("\x1b[13;1:3u", "release"), ("\x1b[13;3:2u", "repeat"), ("\x1b[27;1:3u", "release"),
    ("\x1b[127;1:2u", "repeat"), ("\x1b[9;1:3u", "release"), ("\x1b[32;1:3u", "release"),
    ("\x1b[1;1:3A", "release"), ("\x1b[1;5:2D", "repeat"), ("\x1b[1;1:1B", "press"),
    ("\x1b[15;1:3~", "release"), ("\x1b[3;5:2~", "repeat"), ("\x1b[1;1:3P", "release"),
    ("\x1b[97:65;2:2u", "repeat"), ("\x1b[97:65;2:3u", "release"), ("\x1b[97;1:2;97u", "repeat"),
    ("\x1b[97:65;2:2;65u", "repeat"), ("\x1b[61:43;6:3u", "release"),
]
for seq, phase in CASES:
    ev = one(seq)
    if ev is not None:
        check_attr(seq, ev, "phase", phase)
done("Kitty event types -> phase: ")
