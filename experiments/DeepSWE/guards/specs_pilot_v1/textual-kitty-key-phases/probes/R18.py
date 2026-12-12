# R18: legacy ESC-prefixed events: populated metadata agrees with the public key name.
from guardlib import MODIFIER_PROPS, attr, fail, one_key, prop

for seq in ["\x1b\r", "\x1b ", "\x1b\x08", "\x1b\x01", "\x1b\x1a"]:
    ev = one_key(seq)
    ctx = f"XTermParser().feed({seq!r}) gave key={ev.key!r}"
    tokens = ev.key.split("+")
    want_mods, want_base = tuple(sorted(tokens[:-1])), tokens[-1]
    mods = attr(ev, "modifiers", ctx)
    base = attr(ev, "base_key", ctx)
    if mods and tuple(mods) != want_mods:
        fail(f"{ctx}: modifiers {mods!r} disagree with the key name (expected {want_mods!r})")
    if base is not None and base != want_base:
        fail(f"{ctx}: base_key {base!r} disagrees with the key name (expected {want_base!r})")
    if mods:
        for name in MODIFIER_PROPS:
            if prop(ev, name, ctx) != (name in want_mods):
                fail(f"{ctx}: Key.{name} disagrees with the key name / modifiers {mods!r}")
    if ev.key == "alt+ctrl+a" and (tuple(mods) != ("alt", "ctrl") or base != "a"):
        fail(f"{ctx}: expected modifiers ('alt', 'ctrl') and base_key 'a', got modifiers={mods!r} base_key={base!r}")
