# R7: Key.modifiers is a sorted tuple of the active modifier names.
from guardlib import attr, fail, make_key, one_key

ev = make_key("a", "a")
mods = attr(ev, "modifiers", "events.Key('a', 'a')")
if not isinstance(mods, tuple) or list(mods) != sorted(mods):
    fail(f"events.Key('a', 'a').modifiers: expected a sorted tuple, got {mods!r}")
cases = [
    ("\x1b[97u", ()),
    ("\x1b[97;3u", ("alt",)),
    ("\x1b[97;5u", ("ctrl",)),
    ("\x1b[97;8u", ("alt", "ctrl", "shift")),
    ("\x1b[97;64u", ("alt", "ctrl", "hyper", "meta", "shift", "super")),
    ("\x1b[1;6A", ("ctrl", "shift")),
]
for seq, want in cases:
    ev = one_key(seq)
    mods = attr(ev, "modifiers", f"Key parsed from {seq!r}")
    if not isinstance(mods, tuple) or mods != want:
        fail(f"XTermParser().feed({seq!r}): expected modifiers == {want!r} (a sorted tuple), got {mods!r} "
             f"(key={ev.key!r})")
