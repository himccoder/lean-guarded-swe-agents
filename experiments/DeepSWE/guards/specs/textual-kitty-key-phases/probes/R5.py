# R5: is_press / is_repeat / is_release reflect phase.
from klib import events, one, fail, done, get, show

CASES = [("\x1b[97;1:1u", "press"), ("\x1b[97;1:2u", "repeat"), ("\x1b[97;1:3u", "release"),
         ("\x1b[13;1:3u", "release"), ("\x1b[1;5:2D", "repeat"), ("\x1b[15;1:3~", "release"),
         ("a", "press"), ("\x1b[97;5u", "press")]
evs = []
for seq, phase in CASES:
    ev = one(seq)
    if ev is not None:
        evs.append((f"feed({seq!r})", ev, phase))
try:
    evs.append(("events.Key('a', 'a')", events.Key("a", "a"), "press"))
except Exception as exc:
    fail(f"events.Key('a', 'a') raised {exc!r}")
for label, ev, phase in evs:
    want = {"is_press": phase == "press", "is_repeat": phase == "repeat", "is_release": phase == "release"}
    got = {n: get(ev, n) for n in want}
    if got != want:
        fail(f"{label} (expected phase {phase!r}, phase={show(get(ev, 'phase'))}): expected {want}, got "
             + "{" + ", ".join(f"{n}: {show(v)}" for n, v in got.items()) + "}")
done("is_press/is_repeat/is_release: ")
