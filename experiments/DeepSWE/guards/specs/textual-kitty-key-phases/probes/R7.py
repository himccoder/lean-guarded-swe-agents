# R7: shift/alt/ctrl/super/hyper/meta convenience properties reflect the modifiers.
from klib import one, fail, done, get, show

NAMES = ("shift", "alt", "ctrl", "super", "hyper", "meta")
CASES = [
    ("\x1b[97u", set()), ("\x1b[97;64u", set(NAMES)), ("\x1b[97;2u", {"shift"}), ("\x1b[97;3u", {"alt"}),
    ("\x1b[97;5u", {"ctrl"}), ("\x1b[97;9u", {"super"}), ("\x1b[97;17u", {"hyper"}), ("\x1b[97;33u", {"meta"}),
    ("\x1b[120;7u", {"alt", "ctrl"}), ("\x1b[1;6A", {"ctrl", "shift"}), ("\x1b[97;5:3u", {"ctrl"}),
]
for seq, on in CASES:
    ev = one(seq)
    if ev is None:
        continue
    want = {n: n in on for n in NAMES}
    got = {n: get(ev, n) for n in NAMES}
    if got != want:
        bad = {n: show(got[n]) for n in NAMES if got[n] != want[n]}
        fail(f"feed({seq!r}) key={ev.key!r}: expected {sorted(on) or 'no modifier'} True and others False; wrong: {bad}")
done("modifier convenience properties: ")
