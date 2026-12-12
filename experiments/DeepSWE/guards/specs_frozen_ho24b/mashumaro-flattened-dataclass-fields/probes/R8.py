import h
h.imports()
from dataclasses import dataclass, field
from mashumaro import DataClassDictMixin, field_options
from mashumaro.config import BaseConfig
from mashumaro.exceptions import ExtraKeysError


@dataclass
class Inner(DataClassDictMixin):
    x: int
    y: str


def mk(**opts):
    @dataclass
    class Outer(DataClassDictMixin):
        a: int
        inner: Inner = field(metadata=field_options(flatten=True, **opts))

        class Config(BaseConfig):
            forbid_extra_keys = True
    return Outer


cases = [
    ("plain flatten", dict(), {"a": 1, "x": 2, "y": "s"}),
    ("flatten_prefix='p_'", dict(flatten_prefix="p_"), {"a": 1, "p_x": 2, "p_y": "s"}),
    ("flatten_prefix=True", dict(flatten_prefix=True), {"a": 1, "inner_x": 2, "inner_y": "s"}),
    ("flatten_rename", dict(flatten_rename={"x": "ex", "y": "why"}), {"a": 1, "ex": 2, "why": "s"}),
]
for label, opts, good in cases:
    O = h.build_flat(lambda: mk(**opts), "Outer(forbid_extra_keys) with " + label)
    h.expect_eq("forbid_extra_keys: flattened keys are allowed (%s)" % label,
                h.call("from_dict(%r)" % (good,), lambda: O.from_dict(good)).to_dict(), good)
    bad = dict(good, zzz=1)
    try:
        O.from_dict(bad)
    except ExtraKeysError:
        pass
    except Exception as e:
        h.violated("forbid_extra_keys (%s): from_dict(%r) raised %s instead of ExtraKeysError" % (label, bad, type(e).__name__))
    else:
        h.violated("forbid_extra_keys (%s): from_dict(%r) with unknown key 'zzz' did not raise ExtraKeysError" % (label, bad))
h.passed()
