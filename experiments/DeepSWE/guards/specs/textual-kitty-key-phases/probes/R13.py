# R13: alternate-key metadata uses Textual key names: shifted_key ("plus", "A", "exclamation_mark").
from klib import one, done, check_attr

CASES = [
    ("\x1b[61:43;6u", "plus"), ("\x1b[61:43;2u", "plus"), ("\x1b[61:43;4u", "plus"), ("\x1b[61:43:61;6u", "plus"),
    ("\x1b[61:43;6:3u", "plus"), ("\x1b[97:65;2u", "A"), ("\x1b[97:65;6u", "A"), ("\x1b[49:33;2;33u", "exclamation_mark"),
]
for seq, shifted in CASES:
    ev = one(seq)
    if ev is not None:
        check_attr(seq, ev, "shifted_key", shifted)
done("shifted_key Textual names: ")
