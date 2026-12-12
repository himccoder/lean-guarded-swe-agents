# R14: base_layout_key from the Kitty alternate-keys field, as a Textual key name.
from guardlib import attr, fail, one_key

seq = "\x1b[1089::99;5u"
ev = one_key(seq)
ctx = f"XTermParser().feed({seq!r}) (ctrl + Cyrillic U+0441, base-layout key 'c')"
got = attr(ev, "base_layout_key", ctx)
if got != "c":
    fail(f"{ctx}: expected base_layout_key 'c', got {got!r} (key={ev.key!r})")
