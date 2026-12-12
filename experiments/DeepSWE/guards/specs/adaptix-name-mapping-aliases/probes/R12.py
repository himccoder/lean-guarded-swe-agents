# R12: an alias that collides with another field's primary key, or with another field's alias, raises an error at
# creation (name_mapping(...), Retort(...) or retort.get_loader).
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

    desc = "name_mapping(Pair, aliases={'a': 'x', 'b': 'y'})"
    expect_load(desc, make_retort(desc, lambda: [name_mapping(Pair, aliases={"a": "x", "b": "y"})]),
                {"x": 1, "y": 2}, Pair, Pair(1, 2))

    bad = [
        ("name_mapping(Pair, aliases={'a': 'b'}) (alias of 'a' equals primary key of 'b')",
         lambda: [name_mapping(Pair, aliases={"a": "b"})], Pair),
        ("name_mapping(Pair, aliases={'a': 'z', 'b': 'z'}) (same alias on two fields)",
         lambda: [name_mapping(Pair, aliases={"a": "z", "b": "z"})], Pair),
        ("name_mapping(Pair, aliases={'a': ['x', 'z'], 'b': ['y', 'z']}) (same alias on two fields)",
         lambda: [name_mapping(Pair, aliases={"a": ["x", "z"], "b": ["y", "z"]})], Pair),
        ("name_mapping(Pair, map={'b': 'beta'}, aliases={'a': 'beta'}) (alias of 'a' equals primary key of 'b')",
         lambda: [name_mapping(Pair, map={"b": "beta"}, aliases={"a": "beta"})], Pair),
        ("name_mapping(Profile, name_style=NameStyle.CAMEL, aliases={'user_name': 'emailAddress'})"
         " (alias of 'user_name' equals primary key of 'email_address')",
         lambda: [name_mapping(Profile, name_style=NameStyle.CAMEL, aliases={"user_name": "emailAddress"})], Profile),
        ("name_mapping(Profile, alias_style=NameStyle.CAMEL, aliases={'email_address': 'userName'})"
         " (explicit alias of 'email_address' equals generated alias of 'user_name')",
         lambda: [name_mapping(Profile, alias_style=NameStyle.CAMEL, aliases={"email_address": "userName"})], Profile),
    ]
    for desc, recipe, tp in bad:
        expect_creation_error(desc, recipe, tp)


run(main)
