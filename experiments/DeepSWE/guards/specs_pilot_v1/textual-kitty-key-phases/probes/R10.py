# R10: shift-only printable Kitty events keep the shifted character and metadata.
from guardlib import attr, fail, one_key

for seq in ["\x1b[97:65;2u", "\x1b[97:65;2;65u", "\x1b[97;2;65u"]:
    ev = one_key(seq)
    ctx = f"XTermParser().feed({seq!r}) (shift+a)"
    mods = attr(ev, "modifiers", ctx)
    base = attr(ev, "base_key", ctx)
    if ev.key not in ("A", "shift+a"):
        fail(f"{ctx}: expected key 'A' or 'shift+a', got {ev.key!r}")
    if ev.character != "A":
        fail(f"{ctx}: expected character 'A' (the shifted character), got {ev.character!r}")
    if mods != ("shift",):
        fail(f"{ctx}: expected modifiers ('shift',), got {mods!r}")
    if base != "a":
        fail(f"{ctx}: expected base_key 'a', got {base!r}")
