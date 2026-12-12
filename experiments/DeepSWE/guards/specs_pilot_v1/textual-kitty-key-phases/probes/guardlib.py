"""Shared helpers for the textual-kitty-key-phases probes.

Probes feed raw terminal input to textual's XTermParser (the pre-existing parser the repo's own
tests use) and inspect the resulting textual.events.Key objects.
Exit 1 = requirement violated, exit 2 = probe could not evaluate.
"""

import sys

FIELDS = ("phase", "modifiers", "base_key", "shifted_key", "base_layout_key")
MODIFIER_PROPS = ("shift", "alt", "ctrl", "super", "hyper", "meta")
PHASE_PROPS = {"press": "is_press", "repeat": "is_repeat", "release": "is_release"}


def fail(msg: str) -> None:
    print(msg[:900])
    sys.exit(1)


def unknown(msg: str) -> None:
    print(msg[:900])
    sys.exit(2)


try:
    from textual import events
    from textual._xterm_parser import XTermParser
except Exception as exc:  # the repo imported fine before the change
    fail(f"importing textual.events / textual._xterm_parser failed: {type(exc).__name__}: {exc}")


def describe(evs) -> str:
    parts = []
    for e in evs[:6]:
        if isinstance(e, events.Key):
            parts.append(f"Key(key={e.key!r}, character={e.character!r})")
        else:
            parts.append(type(e).__name__)
    return "[" + ", ".join(parts) + (", ..." if len(evs) > 6 else "") + "]"


def parse(seq: str):
    """Feed seq to a fresh XTermParser, then signal end of input (as the repo's tests do)."""
    try:
        p = XTermParser()
        out = list(p.feed(seq))
        out += list(p.feed(""))
    except Exception as exc:
        fail(f"XTermParser().feed({seq!r}) raised {type(exc).__name__}: {exc}")
    return out


def one_key(seq: str):
    evs = parse(seq)
    if len(evs) != 1 or not isinstance(evs[0], events.Key):
        fail(f"XTermParser().feed({seq!r}): expected exactly one Key event, got {describe(evs)}")
    return evs[0]


def attr(ev, name: str, ctx: str):
    try:
        return getattr(ev, name)
    except AttributeError:
        fail(f"{ctx}: the Key event has no attribute {name!r} (events.Key must expose {name})")
    except Exception as exc:
        fail(f"{ctx}: reading Key.{name} raised {type(exc).__name__}: {exc}")


def prop(ev, name: str, ctx: str):
    """Read a convenience property; it must be a plain attribute (not a method) giving True/False."""
    val = attr(ev, name, ctx)
    if callable(val):
        fail(f"{ctx}: Key.{name} must be a property, but reading it gave a callable {val!r}")
    if val not in (True, False):
        fail(f"{ctx}: Key.{name} should be True or False, got {val!r}")
    return bool(val)


def make_key(key: str, character):
    try:
        return events.Key(key, character)
    except Exception as exc:
        fail(f"events.Key({key!r}, {character!r}) raised {type(exc).__name__}: {exc}")
