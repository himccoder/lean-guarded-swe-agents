import h
h.imports()
from dataclasses import dataclass, field
from typing import Optional
from mashumaro import DataClassDictMixin, field_options


@dataclass
class Inner(DataClassDictMixin):
    x: int
    y: str


def mk(**opts):
    @dataclass
    class Outer(DataClassDictMixin):
        a: int
        inner: Optional[Inner] = field(default=None, metadata=field_options(flatten=True, **opts))
    return Outer


for label, opts, kx, ky in [
    ("plain", {}, "x", "y"),
    ("flatten_prefix='p_'", dict(flatten_prefix="p_"), "p_x", "p_y"),
    ("flatten_prefix=True", dict(flatten_prefix=True), "inner_x", "inner_y"),
    ("flatten_rename", dict(flatten_rename={"x": "ex", "y": "why"}), "ex", "why"),
]:
    O = h.build_flat(lambda: mk(**opts), "Optional[Inner] flattened field (%s)" % label)
    present = O(a=1, inner=Inner(x=2, y="s"))
    h.expect_eq("Optional flattened, value present, to_dict (%s)" % label,
                h.call("to_dict", present.to_dict), {"a": 1, kx: 2, ky: "s"})
    h.expect_eq("Optional flattened, value present, from_dict (%s)" % label,
                h.call("from_dict", lambda: O.from_dict({"a": 1, kx: 2, ky: "s"})), present)
    absent = O(a=1, inner=None)
    d = h.call("to_dict of instance with inner=None (%s)" % label, absent.to_dict)
    if d.get("a") != 1 or kx in d or ky in d:
        h.violated("Optional flattened (%s): to_dict of inner=None should keep 'a': 1 and not contain %r/%r, got %r" % (label, kx, ky, d))
    h.expect_eq("Optional flattened, no child keys, from_dict (%s)" % label,
                h.call("from_dict", lambda: O.from_dict({"a": 1})), absent)
    h.expect_eq("Optional flattened, None round trip (%s)" % label,
                h.call("round trip", lambda: O.from_dict(absent.to_dict())), absent)
h.passed()
