# R4: alias_style (a NameStyle or several) auto-generates, per field, an alias = field name converted to that style;
# works together with name_style (primary key) and explicit aliases.
from dataclasses import dataclass

from lib import api, expect_load, make_retort, run


@dataclass
class Profile:
    user_name: str
    email_address: str
    age: int = 0


def main():
    api()
    from adaptix import NameStyle, name_mapping

    desc = "name_mapping(Profile, alias_style=NameStyle.CAMEL)"
    retort = make_retort(desc, lambda: [name_mapping(Profile, alias_style=NameStyle.CAMEL)])
    expect_load(desc, retort, {"userName": "u", "emailAddress": "e"}, Profile, Profile("u", "e", 0))
    expect_load(desc, retort, {"user_name": "u", "emailAddress": "e", "age": 3}, Profile, Profile("u", "e", 3))
    expect_load(desc, retort, {"user_name": "u", "email_address": "e"}, Profile, Profile("u", "e", 0))

    desc = "name_mapping(Profile, alias_style=[NameStyle.CAMEL, NameStyle.LOWER_KEBAB])"
    retort = make_retort(desc, lambda: [name_mapping(Profile, alias_style=[NameStyle.CAMEL, NameStyle.LOWER_KEBAB])])
    expect_load(desc, retort, {"user-name": "u", "emailAddress": "e"}, Profile, Profile("u", "e", 0))
    expect_load(desc, retort, {"userName": "u", "email-address": "e", "age": 2}, Profile, Profile("u", "e", 2))

    desc = "name_mapping(Profile, name_style=NameStyle.CAMEL, alias_style=NameStyle.UPPER_SNAKE)"
    retort = make_retort(desc, lambda: [
        name_mapping(Profile, name_style=NameStyle.CAMEL, alias_style=NameStyle.UPPER_SNAKE),
    ])
    expect_load(desc, retort, {"USER_NAME": "u", "emailAddress": "e", "AGE": 4}, Profile, Profile("u", "e", 4))
    expect_load(desc, retort, {"userName": "u", "EMAIL_ADDRESS": "e"}, Profile, Profile("u", "e", 0))

    desc = "name_mapping(Profile, aliases={'user_name': 'login'}, alias_style=NameStyle.CAMEL)"
    retort = make_retort(desc, lambda: [
        name_mapping(Profile, aliases={"user_name": "login"}, alias_style=NameStyle.CAMEL),
    ])
    expect_load(desc, retort, {"login": "u", "emailAddress": "e"}, Profile, Profile("u", "e", 0))
    expect_load(desc, retort, {"userName": "u", "email_address": "e"}, Profile, Profile("u", "e", 0))


run(main)
