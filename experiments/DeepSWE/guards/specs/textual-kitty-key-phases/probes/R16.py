# R16: base_layout_key is reported with Textual key names.
from klib import one, done, check_attr

CASES = [("\x1b[1092::97;5u", "a"), ("\x1b[1092:1060:97;2u", "a"), ("\x1b[61:43:61;6u", "equals_sign"),
         ("\x1b[1092::97;5:3u", "a")]
for seq, layout in CASES:
    ev = one(seq)
    if ev is not None:
        check_attr(seq, ev, "base_layout_key", layout)
done("base_layout_key: ")
