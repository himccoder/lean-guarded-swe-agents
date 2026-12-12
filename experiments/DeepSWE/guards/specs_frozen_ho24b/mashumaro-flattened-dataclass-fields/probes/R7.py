import h
h.imports()
from dataclasses import dataclass, field
from typing import Optional
from mashumaro import DataClassDictMixin, field_options
from mashumaro.config import BaseConfig


def define():
    @dataclass
    class Child(DataClassDictMixin):
        n: int
        opt: Optional[str] = None
        big: int = 0

        class Config(BaseConfig):
            omit_none = True
            aliases = {"n": "N"}
            serialize_by_alias = True
            serialization_strategy = {int: {"serialize": str, "deserialize": int}}

    @dataclass
    class Parent(DataClassDictMixin):
        k: int
        c: Child = field(metadata=field_options(flatten=True))
        maybe: Optional[str] = None

    return Child, Parent


Child, Parent = h.build_flat(define, "Parent with flattened Child that has its own Config")
obj = Parent(k=5, c=Child(n=3, opt=None, big=9), maybe=None)
d = h.call("to_dict", obj.to_dict)
want = {"k": 5, "N": "3", "big": "9", "maybe": None}
h.expect_eq("Child's own Config (omit_none, aliases+serialize_by_alias, serialization_strategy for int) "
            "must apply to its flattened keys while Parent's int field keeps default behavior; to_dict", d, want)
back = h.call("from_dict", lambda: Parent.from_dict(want))
h.expect_eq("from_dict with Child's own aliases/strategy", back, obj)
h.passed()
