# R13: alternate (shifted) key metadata uses Textual names: ctrl+shift+'=' with shifted '+'.
from guardlib import attr, fail, one_key

seq = "\x1b[61:43;6u"
ev = one_key(seq)
ctx = f"XTermParser().feed({seq!r}) (ctrl+shift+'=', shifted key '+')"
shifted = attr(ev, "shifted_key", ctx)
if shifted != "plus":
    fail(f"{ctx}: expected shifted_key 'plus', got {shifted!r} (key={ev.key!r})")
if "ctrl+plus" not in ev.aliases:
    fail(f"{ctx}: expected 'ctrl+plus' among Key.aliases, got aliases={ev.aliases!r} (key={ev.key!r})")
