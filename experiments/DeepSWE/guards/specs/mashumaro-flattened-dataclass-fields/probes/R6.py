import h
h.imports()
from dataclasses import dataclass, field
from typing import Annotated
from mashumaro import DataClassDictMixin, field_options
from mashumaro.config import BaseConfig
from mashumaro.types import Alias


@dataclass
class Inner(DataClassDictMixin):
    x: int
    y: str


@dataclass
class Other(DataClassDictMixin):
    y: str
    z: int


FL = field_options(flatten=True)


def c_name():
    @dataclass
    class P(DataClassDictMixin):
        x: int
        inner: Inner = field(metadata=FL)


def c_field_alias():
    @dataclass
    class P(DataClassDictMixin):
        a: int = field(metadata=field_options(alias="x"))
        inner: Inner = field(metadata=FL)


def c_config_alias():
    @dataclass
    class P(DataClassDictMixin):
        a: int
        inner: Inner = field(metadata=FL)

        class Config(BaseConfig):
            aliases = {"a": "x"}


def c_annotated_alias():
    @dataclass
    class P(DataClassDictMixin):
        a: Annotated[int, Alias("x")]
        inner: Inner = field(metadata=FL)


def c_two_children():
    @dataclass
    class P(DataClassDictMixin):
        i: Inner = field(metadata=FL)
        o: Other = field(metadata=FL)


def c_prefix_hits_parent():
    @dataclass
    class P(DataClassDictMixin):
        p_x: int
        inner: Inner = field(metadata=field_options(flatten=True, flatten_prefix="p_"))


def c_rename_hits_parent():
    @dataclass
    class P(DataClassDictMixin):
        a: int
        inner: Inner = field(metadata=field_options(flatten=True, flatten_rename={"x": "a"}))


def c_rename_hits_alias():
    @dataclass
    class P(DataClassDictMixin):
        a: int = field(metadata=field_options(alias="q"))
        inner: Inner = field(metadata=field_options(flatten=True, flatten_rename={"x": "q"}))


def c_rename_hits_other_child():
    @dataclass
    class P(DataClassDictMixin):
        i: Inner = field(metadata=field_options(flatten=True, flatten_rename={"y": "yy"}))
        o: Other = field(metadata=field_options(flatten=True, flatten_rename={"z": "yy"}))


for fn, label in [
    (c_name, "child field 'x' vs parent field 'x'"),
    (c_field_alias, "child field 'x' vs parent field 'a' with field_options(alias='x')"),
    (c_config_alias, "child field 'x' vs parent field 'a' with Config.aliases={'a': 'x'}"),
    (c_annotated_alias, "child field 'x' vs parent field 'a' annotated Alias('x')"),
    (c_two_children, "two flattened children both having field 'y'"),
    (c_prefix_hits_parent, "flatten_prefix='p_' makes child 'x' -> 'p_x' = parent field 'p_x'"),
    (c_rename_hits_parent, "flatten_rename x->'a' vs parent field 'a'"),
    (c_rename_hits_alias, "flatten_rename x->'q' vs parent alias 'q'"),
    (c_rename_hits_other_child, "two flattened children renamed to the same key 'yy'"),
]:
    h.rejects("collision: " + label, fn)

# same shapes without a collision must be accepted
def ok_two_children_prefixed():
    @dataclass
    class P(DataClassDictMixin):
        i: Inner = field(metadata=field_options(flatten=True, flatten_prefix="i_"))
        o: Other = field(metadata=field_options(flatten=True, flatten_prefix="o_"))
    return P


P = h.accepts("two flattened children with distinct prefixes", ok_two_children_prefixed)
obj = P(i=Inner(x=1, y="a"), o=Other(y="b", z=2))
want = {"i_x": 1, "i_y": "a", "o_y": "b", "o_z": 2}
h.expect_eq("to_dict of two prefixed children", h.call("to_dict", obj.to_dict), want)
h.passed()
