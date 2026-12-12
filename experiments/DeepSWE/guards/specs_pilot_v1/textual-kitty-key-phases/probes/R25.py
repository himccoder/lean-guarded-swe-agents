# R25: events.Key(key, character) keeps its existing constructor semantics.
from guardlib import fail, make_key

checks = [
    (("a", None), "character", "a"),
    (("ctrl+a", None), "character", None),
    (("space", " "), "character", " "),
    (("enter", "\r"), "aliases", ["enter", "ctrl+m"]),
    (("tab", "\t"), "aliases", ["tab", "ctrl+i"]),
    (("ctrl+a", None), "aliases", ["ctrl+a"]),
    (("ctrl+a", None), "name", "ctrl_a"),
    (("A", "A"), "name", "upper_a"),
    (("a", "a"), "is_printable", True),
    (("ctrl+a", None), "is_printable", False),
    (("enter", "\r"), "name_aliases", ["enter", "ctrl_m"]),
]
for args, name, want in checks:
    ev = make_key(*args)
    got = getattr(ev, name)
    if got != want:
        fail(f"events.Key{args!r}.{name}: expected {want!r} (as before the change), got {got!r}")
