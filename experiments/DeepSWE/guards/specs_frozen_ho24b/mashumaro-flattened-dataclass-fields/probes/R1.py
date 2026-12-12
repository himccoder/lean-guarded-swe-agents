import h
h.imports()
from dataclasses import dataclass, field
from typing import Optional
from mashumaro import DataClassDictMixin, field_options


def define():
    @dataclass
    class Inner(DataClassDictMixin):
        x: int
        y: str = "dflt"
        tags: list[int] = field(default_factory=list)

    @dataclass
    class Outer(DataClassDictMixin):
        a: int
        inner: Inner = field(metadata=field_options(flatten=True))
        b: str = "bee"

    return Inner, Outer


Inner, Outer = h.build_flat(define, "Outer with flatten=True")
obj = Outer(a=1, inner=Inner(x=2, y="s", tags=[1, 2]), b="q")
d = h.call("to_dict", obj.to_dict)
h.expect_eq("to_dict merges child fields into the parent dict", d,
            {"a": 1, "x": 2, "y": "s", "tags": [1, 2], "b": "q"})
if "inner" in d:
    h.violated("to_dict output still contains a nested 'inner' key: %r" % (d,))
h.expect_eq("round trip from_dict(to_dict(obj))", h.call("from_dict", lambda: Outer.from_dict(d)), obj)
# child defaults apply when child keys are absent from the flat dict
got = h.call("from_dict with only required keys", lambda: Outer.from_dict({"a": 1, "x": 7}))
h.expect_eq("from_dict({'a':1,'x':7}) uses child/parent defaults", got,
            Outer(a=1, inner=Inner(x=7), b="bee"))
# a required child field missing from the flat dict is an error
try:
    Outer.from_dict({"a": 1, "y": "s"})
except Exception:
    pass
else:
    h.violated("Outer.from_dict({'a': 1, 'y': 's'}) lacks required child field 'x' but did not raise")
h.passed()
