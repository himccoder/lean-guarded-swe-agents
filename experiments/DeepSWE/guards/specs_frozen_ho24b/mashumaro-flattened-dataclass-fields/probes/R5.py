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


h.accepts("flatten_rename with valid child field names", lambda: mk(flatten_rename={"x": "ex", "y": "why"}))
h.rejects("flatten_rename key 'nope' is not a field of Inner", lambda: mk(flatten_rename={"nope": "z"}))
h.rejects("flatten_rename has valid key 'x' plus unknown key 'nope'", lambda: mk(flatten_rename={"x": "ex", "nope": "z"}))
h.rejects("flatten_rename maps both 'x' and 'y' to the same name 'same'", lambda: mk(flatten_rename={"x": "same", "y": "same"}))
h.passed()
