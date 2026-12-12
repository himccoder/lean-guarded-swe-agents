# R8: explicit aliases are literal: name_style converts only the primary key, never the alias strings.
from dataclasses import dataclass

from lib import api, expect_load, expect_load_error, make_retort, run


@dataclass
class Profile:
    user_name: str
    email_address: str


def main():
    api()
    from adaptix import NameStyle, name_mapping

    aliases = {"user_name": "user_login", "email_address": ["mail", "e_mail"]}
    desc = f"name_mapping(Profile, name_style=NameStyle.CAMEL, aliases={aliases!r})"
    retort = make_retort(desc, lambda: [name_mapping(Profile, name_style=NameStyle.CAMEL, aliases=aliases)])
    expect_load(desc, retort, {"user_login": "u", "e_mail": "e"}, Profile, Profile("u", "e"))
    expect_load(desc, retort, {"userName": "u", "mail": "e"}, Profile, Profile("u", "e"))
    expect_load_error(desc + " ('userLogin'/'eMail' are not aliases: aliases must not be name_style-converted)",
                      retort, {"userLogin": "u", "eMail": "e"}, Profile)

    # the primary key is 'userName' here, so the literal alias 'user_name' is a distinct, valid alias
    desc = "name_mapping(Profile, name_style=NameStyle.CAMEL, aliases={'user_name': 'user_name'})"
    retort = make_retort(desc, lambda: [
        name_mapping(Profile, name_style=NameStyle.CAMEL, aliases={"user_name": "user_name"}),
    ])
    expect_load(desc, retort, {"user_name": "u", "emailAddress": "e"}, Profile, Profile("u", "e"))
    expect_load(desc, retort, {"userName": "u", "emailAddress": "e"}, Profile, Profile("u", "e"))


run(main)
