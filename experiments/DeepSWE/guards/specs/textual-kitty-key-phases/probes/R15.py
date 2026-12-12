# R15: shifted forms of alternate-key shortcuts match for other modifier combos, keys and phases
#      (alias = non-shift modifiers + Textual name of the shifted key).
from klib import one, fail, done

CASES = [
    ("\x1b[61:43;4u", "alt+plus"), ("\x1b[61:43;6:2u", "ctrl+plus"), ("\x1b[61:43:61;6u", "ctrl+plus"),
    ("\x1b[49:33;6u", "ctrl+exclamation_mark"), ("\x1b[61:43;2u", "plus"),
]
for seq, alias in CASES:
    ev = one(seq)
    if ev is None:
        continue
    aliases = getattr(ev, "aliases", [])
    if alias not in aliases:
        fail(f"feed({seq!r}): expected {alias!r} in event.aliases, got key={ev.key!r} aliases={aliases!r}")
done("shifted-form aliases: ")
