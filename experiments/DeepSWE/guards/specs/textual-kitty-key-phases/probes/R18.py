# R18 (preserve): legacy (non-Kitty) input keeps its existing keys and characters.
from klib import parse, fail, done

CASES = [
    ("a", [("a", "a")]), ("A", [("A", "A")]), ("1", [("1", "1")]), ("abc", [("a", "a"), ("b", "b"), ("c", "c")]),
    ("\x1ba", [("alt+a", "a")]), ("\x1bz", [("alt+z", "z")]), ("\x1bA", [("alt+shift+a", "A")]),
    ("\r", [("enter", "\r")]), (" ", [("space", " ")]), ("\x7f", [("backspace", "\x7f")]),
    ("\x08", [("backspace", "\x08")]), ("\x01", [("ctrl+a", "\x01")]), ("\x1a", [("ctrl+z", "\x1a")]),
    ("\t", [("tab", "\t")]), ("\x1b", [("escape", "\x1b")]), ("\x1b\x1b", [("escape", "\x1b"), ("escape", "\x1b")]),
    ("\x1b[A", [("up", None)]), ("\x1b[Z", [("shift+tab", None)]), ("\x1b\t", [("shift+tab", None)]),
    ("\x1b[3~", [("delete", None)]), ("\x1bOP", [("f1", None)]), ("+", [("plus", "+")]), ("!", [("exclamation_mark", "!")]),
    ("abc\x1b[13~123", [(c, c) for c in "abc"] + [("f3", None)] + [(c, c) for c in "123"]),
]
for seq, want in CASES:
    keys, err = parse(seq)
    if err:
        fail(err)
        continue
    got = [(k.key, k.character) for k in keys]
    if got != want:
        fail(f"feed({seq!r}): expected (key, character) {want!r} (existing behaviour), got {got!r}")
done("legacy key behaviour changed: ")
