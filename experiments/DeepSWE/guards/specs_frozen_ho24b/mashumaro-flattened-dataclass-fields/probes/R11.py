import h
h.imports()
from dataclasses import dataclass, field
from mashumaro import DataClassDictMixin, field_options
from mashumaro.config import BaseConfig


@dataclass
class Inner(DataClassDictMixin):
    x: int


def define():
    @dataclass
    class Plain(DataClassDictMixin):
        a: int
        inner: Inner
        s: str = field(default="v", metadata=field_options(alias="S", serialize=lambda v: v.upper(), deserialize=lambda v: v.lower()))

    @dataclass
    class ExplicitFalse(DataClassDictMixin):
        a: int
        inner: Inner = field(metadata=field_options(flatten=False))

    @dataclass
    class OtherMeta(DataClassDictMixin):
        a: int
        inner: Inner = field(metadata=field_options(alias="in"))

        class Config(BaseConfig):
            serialize_by_alias = True

    return Plain, ExplicitFalse, OtherMeta


Plain, ExplicitFalse, OtherMeta = h.build(define, "classes without flatten")
h.expect_eq("nested dataclass field without flatten stays nested, to_dict",
            h.call("to_dict", Plain(a=1, inner=Inner(2), s="q").to_dict), {"a": 1, "inner": {"x": 2}, "s": "Q"})
h.expect_eq("nested dataclass field without flatten, from_dict",
            h.call("from_dict", lambda: Plain.from_dict({"a": 1, "inner": {"x": 2}, "S": "Q"})),
            Plain(a=1, inner=Inner(2), s="q"))
h.expect_eq("field_options(flatten=False) keeps the field nested",
            h.call("to_dict", ExplicitFalse(a=1, inner=Inner(2)).to_dict), {"a": 1, "inner": {"x": 2}})
h.expect_eq("alias and serialize_by_alias unaffected",
            h.call("to_dict", OtherMeta(a=1, inner=Inner(2)).to_dict), {"a": 1, "in": {"x": 2}})
opts = field_options(alias="z", serialize=str)
if opts.get("alias") != "z" or opts.get("serialize") is not str:
    h.violated("field_options(alias='z', serialize=str) no longer carries alias/serialize: %r" % (opts,))
h.passed()
