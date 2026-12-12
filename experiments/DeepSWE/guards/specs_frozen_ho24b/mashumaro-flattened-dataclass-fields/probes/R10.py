import h
h.imports()
from dataclasses import dataclass, field
from typing import Optional
from mashumaro import DataClassDictMixin, field_options
from mashumaro.mixins.json import DataClassJSONMixin


def define():
    @dataclass
    class Leaf(DataClassDictMixin):
        v: int

    @dataclass
    class Mid(DataClassDictMixin):
        m: str
        leaf: Leaf = field(metadata=field_options(flatten=True, flatten_prefix="l_"))

    @dataclass
    class Pt(DataClassDictMixin):
        px: int
        py: int

    @dataclass
    class Top(DataClassJSONMixin):
        t: int
        mid: Mid = field(metadata=field_options(flatten=True, flatten_prefix="mid_"))
        start: Pt = field(metadata=field_options(flatten=True, flatten_prefix="s_"))
        end: Pt = field(metadata=field_options(flatten=True, flatten_prefix="e_"))

    @dataclass
    class Holder(DataClassDictMixin):
        items: list[Top]
        by_name: dict[str, Top]

    return Leaf, Mid, Pt, Top, Holder


Leaf, Mid, Pt, Top, Holder = h.build_flat(define, "nested/multiple flattened fields")
obj = Top(t=1, mid=Mid(m="mm", leaf=Leaf(v=9)), start=Pt(1, 2), end=Pt(3, 4))
want = {"t": 1, "mid_m": "mm", "mid_l_v": 9, "s_px": 1, "s_py": 2, "e_px": 3, "e_py": 4}
h.expect_eq("two-level and repeated flatten, to_dict", h.call("to_dict", obj.to_dict), want)
h.expect_eq("two-level and repeated flatten, from_dict", h.call("from_dict", lambda: Top.from_dict(want)), obj)
import json
s = h.call("to_json", obj.to_json)
h.expect_eq("to_json parses to the flat dict", json.loads(s), want)
h.expect_eq("from_json", h.call("from_json", lambda: Top.from_json(s)), obj)
holder = Holder(items=[obj, obj], by_name={"k": obj})
hd = h.call("Holder.to_dict", holder.to_dict)
h.expect_eq("flattened class inside list/dict fields of another dataclass, to_dict", hd,
            {"items": [want, want], "by_name": {"k": want}})
h.expect_eq("flattened class inside list/dict fields, from_dict", h.call("Holder.from_dict", lambda: Holder.from_dict(hd)), holder)
h.passed()
