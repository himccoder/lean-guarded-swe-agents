"""Shared helpers for the textual-kitty-key-phases probes.

Exit codes: 0 = requirement holds, 1 = violated (1-5 lines on stdout), 2 = probe could not evaluate.
"""

from __future__ import annotations

import inspect
import sys

MISSING = object()
_FAILS: list[str] = []


def bail(msg: str) -> None:
    """Probe's own problem: no information."""
    print(f"probe could not evaluate: {msg}")
    sys.exit(2)


try:
    from textual import events
    from textual._xterm_parser import XTermParser
except Exception as exc:  # pragma: no cover
    bail(f"cannot import textual / XTermParser: {exc!r}")


def fail(msg: str) -> None:
    _FAILS.append(msg)


def done(header: str = "") -> None:
    if _FAILS:
        n = len(_FAILS)
        print(f"{header}{n} violation(s); first ones:" if header else f"{n} violation(s); first ones:")
        for m in _FAILS[:4]:
            print("  " + m[:400])
        sys.exit(1)
    sys.exit(0)


def parse(seq: str):
    """Feed `seq` then EOF to a fresh XTermParser; return (list_of_Key_events, error_or_None)."""
    p = XTermParser()
    try:
        evs = list(p.feed(seq)) + list(p.feed(""))
    except Exception as exc:
        return None, f"XTermParser().feed({seq!r}) raised {exc!r}"
    return [e for e in evs if isinstance(e, events.Key)], None


def one(seq: str):
    """Parse `seq`, expecting exactly one Key event. Returns the event or None (after recording a failure)."""
    keys, err = parse(seq)
    if err:
        fail(err)
        return None
    if len(keys) != 1:
        fail(
            f"feed({seq!r}): expected exactly 1 Key event, got {len(keys)}: "
            f"{[k.key for k in keys][:10]}"
        )
        return None
    return keys[0]


def get(ev, name: str):
    try:
        return getattr(ev, name)
    except AttributeError:
        return MISSING
    except Exception as exc:
        return f"<{name} raised {exc!r}>"


def show(v) -> str:
    return "<missing attribute>" if v is MISSING else repr(v)


def check_attr(seq: str, ev, name: str, expected) -> bool:
    v = get(ev, name)
    if v is MISSING or v != expected or (type(expected) is tuple and type(v) is not tuple):
        fail(f"feed({seq!r}): expected {name}={expected!r}, got {name}={show(v)} (key={ev.key!r})")
        return False
    return True


def check_in(seq: str, ev, name: str, allowed) -> bool:
    v = get(ev, name)
    if v is MISSING or v not in allowed:
        fail(f"feed({seq!r}): expected {name} in {sorted(map(repr, allowed))}, got {show(v)} (key={ev.key!r})")
        return False
    return True


def is_property(cls, name: str) -> bool:
    return isinstance(inspect.getattr_static(cls, name, None), property)
