import h
h.imports()
from dataclasses import dataclass, field
from typing import Optional
from mashumaro import DataClassDictMixin, field_options


class Plain:
    pass


@dataclass
class Inner(DataClassDictMixin):
    x: int


def mk(tp, **opts):
    @dataclass
    class Outer(DataClassDictMixin):
        a: int
        v: tp = field(metadata=field_options(flatten=True, **opts))
    return Outer


h.accepts("flatten=True on a dataclass-typed field", lambda: mk(Inner))
for label, tp in [("int", int), ("str", str), ("dict[str, int]", dict[str, int]),
                  ("list[Inner]", list[Inner]), ("a non-dataclass class", Plain)]:
    h.rejects("flatten=True on a field of type " + label, lambda: mk(tp))
h.rejects("flatten=True with flatten_prefix='p_' on a field of type int", lambda: mk(int, flatten_prefix="p_"))
h.passed()
