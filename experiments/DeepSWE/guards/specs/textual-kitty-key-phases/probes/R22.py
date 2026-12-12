# R22: events.Key accepts the new fields as keyword arguments (phase default "press") and stores them.
from klib import events, fail, done

Key = events.Key
cases = [
    (("a", "a"), dict(phase="release"), dict(phase="release", is_release=True, is_press=False, is_repeat=False)),
    (("ctrl+a", None), dict(phase="repeat", modifiers=("ctrl",), base_key="a"),
     dict(phase="repeat", is_repeat=True, modifiers=("ctrl",), base_key="a", ctrl=True, shift=False, alt=False)),
    (("ctrl+shift+equals_sign", None),
     dict(modifiers=("ctrl", "shift"), base_key="equals_sign", shifted_key="plus", base_layout_key="equals_sign"),
     dict(phase="press", is_press=True, modifiers=("ctrl", "shift"), base_key="equals_sign", shifted_key="plus",
          base_layout_key="equals_sign", ctrl=True, shift=True, meta=False)),
]
for args, kwargs, want in cases:
    call = f"events.Key({', '.join(map(repr, args))}, {', '.join(f'{k}={v!r}' for k, v in kwargs.items())})"
    try:
        ev = Key(*args, **kwargs)
    except Exception as exc:
        fail(f"{call} raised {exc!r}")
        continue
    bad = {}
    for name, value in want.items():
        try:
            got = getattr(ev, name)
        except Exception as exc:
            got = f"<{exc!r}>"
        if got != value:
            bad[name] = got
    if bad:
        fail(f"{call}: wrong values {bad}; expected {dict((k, want[k]) for k in bad)}")
done("events.Key keyword fields: ")
