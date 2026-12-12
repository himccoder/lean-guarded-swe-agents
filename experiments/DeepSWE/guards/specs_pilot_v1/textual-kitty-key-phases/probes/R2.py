# R2: the five new fields are stored fields, not computed properties.
import functools
import inspect

from guardlib import FIELDS, attr, events, fail, make_key

ev = make_key("a", "a")
for name in FIELDS:
    attr(ev, name, "events.Key('a', 'a')")
    static = inspect.getattr_static(events.Key, name, None)
    if isinstance(static, (property, functools.cached_property)):
        fail(f"events.Key.{name} is defined as a {type(static).__name__}; the task asks for a stored field "
             f"(set on the instance), with is_press/shift/... as the convenience properties")
