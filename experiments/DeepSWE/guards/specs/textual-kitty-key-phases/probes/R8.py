# R8: shift-only printable Kitty events keep the shifted character and metadata:
#     character "A", modifiers ("shift",), base_key "a"; public key "A" or "shift+a".
from klib import one, done, check_attr, check_in

KEYS = {"A", "shift+a"}
# Forms that carry the shifted character (alternate-key field and/or associated text).
WITH_CHAR = ["\x1b[97:65;2u", "\x1b[97;2;65u", "\x1b[97:65;2;65u", "\x1b[97:65:97;2;65u",
             "\x1b[97:65;2:1u", "\x1b[97:65;2:2u", "\x1b[97:65;2:2;65u"]
for seq in WITH_CHAR:
    ev = one(seq)
    if ev is None:
        continue
    check_attr(seq, ev, "character", "A")
    check_attr(seq, ev, "modifiers", ("shift",))
    check_attr(seq, ev, "base_key", "a")
    check_in(seq, ev, "key", KEYS)
# Forms whose character is not checked: bare CSI 97;2u (no shifted char in the sequence) and a release event.
for seq in ["\x1b[97;2u", "\x1b[97:65;2:3u"]:
    ev = one(seq)
    if ev is None:
        continue
    check_attr(seq, ev, "modifiers", ("shift",))
    check_attr(seq, ev, "base_key", "a")
    check_in(seq, ev, "key", KEYS)
done("shift-only printable Kitty events: ")
