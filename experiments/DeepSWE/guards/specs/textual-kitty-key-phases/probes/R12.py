# R12: associated-text-only events (key code 0) use the text as both key and character.
from klib import one, fail, done, get, show

for seq, text in [("\x1b[0;1;97u", "a"), ("\x1b[0;;97u", "a"), ("\x1b[0;1;233u", "é"), ("\x1b[0;;120u", "x")]:
    ev = one(seq)
    if ev is None:
        continue
    if ev.key != text or get(ev, "character") != text:
        fail(f"feed({seq!r}): expected key={text!r} and character={text!r}, got key={ev.key!r} "
             f"character={show(get(ev, 'character'))}")
done("key-code 0 associated text: ")
