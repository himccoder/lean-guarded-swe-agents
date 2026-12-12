# R11: alias_style-generated aliases equal to their own field's primary key are pruned silently: no error at creation,
# loading by primary key (and by the remaining generated aliases) works, also under ExtraForbid.
from dataclasses import dataclass

from lib import api, expect_load, make_retort, run


@dataclass
class Pair:
    a: int
    b: int


@dataclass
class Profile:
    user_name: str
    email_address: str
    age: int = 0


def main():
    api()
    from adaptix import ExtraForbid, NameStyle, name_mapping

    cases = [
        ("name_mapping(Pair, alias_style=NameStyle.CAMEL)",
         lambda: [name_mapping(Pair, alias_style=NameStyle.CAMEL)], [({"a": 1, "b": 2}, Pair(1, 2))], Pair),
        ("name_mapping(Pair, alias_style=[NameStyle.LOWER_SNAKE], extra_in=ExtraForbid())",
         lambda: [name_mapping(Pair, alias_style=[NameStyle.LOWER_SNAKE], extra_in=ExtraForbid())],
         [({"a": 1, "b": 2}, Pair(1, 2))], Pair),
        ("name_mapping(Profile, alias_style=NameStyle.LOWER_SNAKE)",
         lambda: [name_mapping(Profile, alias_style=NameStyle.LOWER_SNAKE)],
         [({"user_name": "u", "email_address": "e", "age": 1}, Profile("u", "e", 1))], Profile),
        ("name_mapping(Profile, name_style=NameStyle.CAMEL, alias_style=[NameStyle.CAMEL, NameStyle.LOWER_KEBAB])",
         lambda: [name_mapping(Profile, name_style=NameStyle.CAMEL, alias_style=[NameStyle.CAMEL, NameStyle.LOWER_KEBAB])],
         [({"userName": "u", "emailAddress": "e", "age": 2}, Profile("u", "e", 2)),
          ({"user-name": "u", "emailAddress": "e"}, Profile("u", "e", 0))], Profile),
        ("name_mapping(Profile, name_style=NameStyle.CAMEL, alias_style=NameStyle.CAMEL, extra_in=ExtraForbid())",
         lambda: [name_mapping(Profile, name_style=NameStyle.CAMEL, alias_style=NameStyle.CAMEL, extra_in=ExtraForbid())],
         [({"userName": "u", "emailAddress": "e", "age": 3}, Profile("u", "e", 3))], Profile),
    ]
    for desc, recipe, loads, tp in cases:
        retort = make_retort(desc, recipe)
        for data, expected in loads:
            expect_load(desc, retort, data, tp, expected)


run(main)
