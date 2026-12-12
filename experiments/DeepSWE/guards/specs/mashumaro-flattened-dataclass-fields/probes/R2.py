import h
h.imports()
from dataclasses import dataclass, field
from mashumaro import DataClassDictMixin, field_options


@dataclass
class Inner(DataClassDictMixin):
    x: int
    y: str


def mk(**opts):
    @dataclass
    class Outer(DataClassDictMixin):
        a: int
        inner: Inner = field(metadata=field_options(flatten=True, **opts))
    return Outer


# (label, options, expected flat dict for a=1, x=2, y='s')
cases = [
    ("flatten_prefix='p_'", dict(flatten_prefix="p_"), {"a": 1, "p_x": 2, "p_y": "s"}),
    ("flatten_prefix=True (field name + '_')", dict(flatten_prefix=True), {"a": 1, "inner_x": 2, "inner_y": "s"}),
    ("flatten_rename={'x': 'ex', 'y': 'why'}", dict(flatten_rename={"x": "ex", "y": "why"}), {"a": 1, "ex": 2, "why": "s"}),
]
for label, opts, want in cases:
    O = h.build_flat(lambda: mk(**opts), "Outer with " + label)
    obj = O(a=1, inner=Inner(x=2, y="s"))
    h.expect_eq("to_dict with " + label, h.call("to_dict", obj.to_dict), want)
    h.expect_eq("from_dict with " + label, h.call("from_dict", lambda: O.from_dict(want)), obj)

# a prefix lets a child key that equals a parent field name coexist
@dataclass
class Clash(DataClassDictMixin):
    a: int


def mk2(**opts):
    @dataclass
    class P(DataClassDictMixin):
        a: int
        c: Clash = field(metadata=field_options(flatten=True, **opts))
    return P


P = h.accepts("child field 'a' with flatten_prefix='c_' next to parent field 'a'", lambda: mk2(flatten_prefix="c_"))
obj = P(a=1, c=Clash(a=2))
h.expect_eq("to_dict with prefix avoiding a name clash", h.call("to_dict", obj.to_dict), {"a": 1, "c_a": 2})
h.expect_eq("from_dict with prefix avoiding a name clash", h.call("from_dict", lambda: P.from_dict({"a": 1, "c_a": 2})), obj)
P = h.accepts("child field 'a' with flatten_prefix=True next to parent field 'a'", lambda: mk2(flatten_prefix=True))
obj = P(a=1, c=Clash(a=2))
h.expect_eq("to_dict with auto prefix avoiding a name clash", h.call("to_dict", obj.to_dict), {"a": 1, "c_a": 2})
P = h.accepts("child field 'a' renamed to 'ca' next to parent field 'a'", lambda: mk2(flatten_rename={"a": "ca"}))
obj = P(a=1, c=Clash(a=2))
h.expect_eq("to_dict with rename avoiding a name clash", h.call("to_dict", obj.to_dict), {"a": 1, "ca": 2})
h.passed()
