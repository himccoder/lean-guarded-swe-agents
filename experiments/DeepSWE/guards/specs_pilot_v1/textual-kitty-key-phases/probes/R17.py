# R17: legacy ESC-prefixed space (alt+space) keeps character " ".
from guardlib import fail, one_key

seq = "\x1b "
ev = one_key(seq)
if ev.character != " ":
    fail(f"XTermParser().feed({seq!r}) (legacy alt+space): expected character ' ', got {ev.character!r} "
         f"(key={ev.key!r})")
