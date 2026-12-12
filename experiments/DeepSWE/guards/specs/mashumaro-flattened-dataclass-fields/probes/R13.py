import h
h.imports()
from dataclasses import dataclass, field
from mashumaro import DataClassDictMixin, field_options


@dataclass
class Inner(DataClassDictMixin):
    x: int
    y: str


def define():
    @dataclass
    class Outer(DataClassDictMixin):
        a: int
        inner: Inner = field(metadata=field_options(flatten=True, flatten_rename={"x": "ex"}))
    return Outer


Outer = h.build_flat(define, "Outer with partial flatten_rename")
obj = Outer(a=1, inner=Inner(x=2, y="s"))
h.expect_eq("flatten_rename only lists 'x': unlisted child field 'y' keeps its own name, to_dict",
            h.call("to_dict", obj.to_dict), {"a": 1, "ex": 2, "y": "s"})
h.expect_eq("partial rename from_dict", h.call("from_dict", lambda: Outer.from_dict({"a": 1, "ex": 2, "y": "s"})), obj)
h.passed()
