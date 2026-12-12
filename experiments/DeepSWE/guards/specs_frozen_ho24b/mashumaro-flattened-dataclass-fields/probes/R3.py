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


# each alone is fine (precondition of the check below)
h.accepts("flatten_prefix alone", lambda: mk(flatten_prefix="p_"))
h.accepts("flatten_rename alone", lambda: mk(flatten_rename={"x": "ex"}))
h.rejects("flatten_prefix='p_' together with flatten_rename", lambda: mk(flatten_prefix="p_", flatten_rename={"x": "ex"}))
h.rejects("flatten_prefix=True together with flatten_rename", lambda: mk(flatten_prefix=True, flatten_rename={"x": "ex"}))
h.passed()
