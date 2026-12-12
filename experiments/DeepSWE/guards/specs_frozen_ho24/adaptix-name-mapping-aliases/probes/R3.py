# R3: aliases are overlay-mergeable, first-wins-per-field: with several matching name_mapping providers
# (default chain), a field takes its aliases from the first provider in the recipe that defines aliases for it;
# fields not mentioned there take aliases from later providers.
from dataclasses import dataclass

from lib import api, expect_load, expect_load_error, make_retort, run


@dataclass
class Pair:
    a: int
    b: int


def main():
    api()
    from adaptix import ExtraForbid, name_mapping

    desc = ("recipe=[name_mapping(Pair, aliases={'a': 'x'}), name_mapping(Pair, aliases={'a': 'y', 'b': 'z'})]")
    retort = make_retort(desc, lambda: [
        name_mapping(Pair, aliases={"a": "x"}),
        name_mapping(Pair, aliases={"a": "y", "b": "z"}),
    ])
    expect_load(desc, retort, {"a": 1, "b": 2}, Pair, Pair(1, 2))
    expect_load(desc, retort, {"x": 1, "z": 2}, Pair, Pair(1, 2))
    expect_load(desc, retort, {"x": 1, "b": 2}, Pair, Pair(1, 2))
    # first-wins-per-field: 'a' uses only the first provider's aliases, so 'y' is not an alias of 'a'
    expect_load_error(desc + " ('y' must not be an alias of 'a': first provider wins for field 'a')",
                      retort, {"y": 1, "z": 2}, Pair)

    desc = ("recipe=[name_mapping(Pair, extra_in=ExtraForbid()), name_mapping(Pair, aliases={'a': 'x'})]")
    retort = make_retort(desc, lambda: [
        name_mapping(Pair, extra_in=ExtraForbid()),
        name_mapping(Pair, aliases={"a": "x"}),
    ])
    expect_load(desc, retort, {"x": 1, "b": 2}, Pair, Pair(1, 2))
    expect_load(desc, retort, {"a": 1, "b": 2}, Pair, Pair(1, 2))

    desc = ("recipe=[name_mapping(Pair, aliases={'b': 'z'}), name_mapping(aliases={'a': 'x'})]")
    retort = make_retort(desc, lambda: [
        name_mapping(Pair, aliases={"b": "z"}),
        name_mapping(aliases={"a": "x"}),
    ])
    expect_load(desc, retort, {"x": 1, "z": 2}, Pair, Pair(1, 2))


run(main)
