# R14: ctrl+shift+= with shifted key '+' (CSI 61:43;6u) has alias "ctrl+plus" (and modifiers/base metadata).
from klib import one, fail, done, check_attr

seq = "\x1b[61:43;6u"
ev = one(seq)
if ev is not None:
    aliases = getattr(ev, "aliases", [])
    if "ctrl+plus" not in aliases:
        fail(f"feed({seq!r}): expected 'ctrl+plus' in event.aliases, got key={ev.key!r} aliases={aliases!r}")
    check_attr(seq, ev, "shifted_key", "plus")
done("ctrl+plus alias: ")
