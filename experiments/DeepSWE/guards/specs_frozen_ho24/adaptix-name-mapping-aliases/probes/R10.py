# R10: an explicit alias equal to its own field's primary key (after map / name_style) raises an error at creation
# (name_mapping(...), Retort(...) or retort.get_loader), before any data is loaded.
from dataclasses import dataclass

from lib import api, expect_creation_error, expect_load, make_retort, run


@dataclass
class Pair:
    a: int
    b: int


@dataclass
class Profile:
    user_name: str
    email_address: str


def main():
    api()
    from adaptix import NameStyle, name_mapping

    # sanity: a valid alias configuration works (the interface exists)
    desc = "name_mapping(Pair, aliases={'a': 'x'})"
    expect_load(desc, make_retort(desc, lambda: [name_mapping(Pair, aliases={"a": "x"})]), {"x": 1, "b": 2}, Pair, Pair(1, 2))

    bad = [
        ("name_mapping(Pair, aliases={'a': 'a'})", lambda: [name_mapping(Pair, aliases={"a": "a"})], Pair),
        ("name_mapping(Pair, aliases={'a': ['x', 'a']})", lambda: [name_mapping(Pair, aliases={"a": ["x", "a"]})], Pair),
        ("name_mapping(Pair, map={'a': 'first'}, aliases={'a': 'first'})",
         lambda: [name_mapping(Pair, map={"a": "first"}, aliases={"a": "first"})], Pair),
        ("name_mapping(Profile, name_style=NameStyle.CAMEL, aliases={'user_name': 'userName'})",
         lambda: [name_mapping(Profile, name_style=NameStyle.CAMEL, aliases={"user_name": "userName"})], Profile),
    ]
    for desc, recipe, tp in bad:
        expect_creation_error(desc + " (alias equals the field's own primary key)", recipe, tp)


run(main)
