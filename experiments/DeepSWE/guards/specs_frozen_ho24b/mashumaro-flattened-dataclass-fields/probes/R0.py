import h
h.imports()
from dataclasses import dataclass, field
from mashumaro import DataClassDictMixin, field_options


def define():
    @dataclass
    class Inner(DataClassDictMixin):
        x: int
        y: str

    @dataclass
    class Outer(DataClassDictMixin):
        a: int
        inner: Inner = field(metadata=field_options(flatten=True))

    return Inner, Outer


Inner, Outer = h.build_flat(define, "Outer with field_options(flatten=True)")
obj = Outer(a=1, inner=Inner(x=2, y="s"))
d = h.call("Outer.to_dict()", obj.to_dict)
h.expect_eq("Outer(a=1, inner=Inner(x=2, y='s')).to_dict() with flatten=True", d,
            {"a": 1, "x": 2, "y": "s"})
back = h.call("Outer.from_dict(flat dict)", lambda: Outer.from_dict({"a": 1, "x": 2, "y": "s"}))
h.expect_eq("Outer.from_dict({'a': 1, 'x': 2, 'y': 's'})", back, obj)
h.passed()
