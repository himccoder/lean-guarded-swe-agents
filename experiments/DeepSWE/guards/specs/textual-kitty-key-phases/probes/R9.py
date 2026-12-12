# R9: same shift-only rule for a non-letter printable key (shift+1 -> "!") with shifted key / text present.
from klib import one, done, check_attr, check_in

for seq in ["\x1b[49:33;2u", "\x1b[49;2;33u", "\x1b[49:33;2;33u"]:
    ev = one(seq)
    if ev is None:
        continue
    check_attr(seq, ev, "character", "!")
    check_attr(seq, ev, "modifiers", ("shift",))
    check_attr(seq, ev, "base_key", "1")
    check_in(seq, ev, "key", {"exclamation_mark", "shift+1"})
done("shift-only printable (non-letter): ")
