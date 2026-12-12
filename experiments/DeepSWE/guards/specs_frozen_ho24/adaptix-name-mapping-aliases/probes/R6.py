# R6: under ExtraForbid, alias keys (explicit and generated) are recognized keys, while unknown keys are still rejected.
from dataclasses import dataclass

from lib import api, expect_extra_fields_error, expect_load, make_retort, run


@dataclass
class Item:
    item_id: int
    title: str
    price: int = 0


@dataclass
class Profile:
    user_name: str
    email_address: str
    age: int = 0


def main():
    api()
    from adaptix import DebugTrail, ExtraForbid, NameStyle, name_mapping

    aliases = {"item_id": "id", "title": ["name", "label"], "price": "cost"}
    for dt in (DebugTrail.ALL, DebugTrail.FIRST, DebugTrail.DISABLE):
        desc = f"name_mapping(Item, aliases={aliases!r}, extra_in=ExtraForbid()) with Retort(debug_trail={dt})"
        retort = make_retort(desc, lambda: [name_mapping(Item, aliases=aliases, extra_in=ExtraForbid())], debug_trail=dt)
        expect_load(desc, retort, {"id": 1, "name": "n"}, Item, Item(1, "n", 0))
        expect_load(desc, retort, {"id": 1, "label": "l", "cost": 4}, Item, Item(1, "l", 4))
        expect_load(desc, retort, {"item_id": 1, "title": "t", "price": 2}, Item, Item(1, "t", 2))
        expect_extra_fields_error(desc + " (unknown key 'zzz' must still be rejected)",
                                  retort, {"id": 1, "name": "n", "zzz": 0}, Item)

        desc = (f"name_mapping(Profile, name_style=NameStyle.CAMEL, alias_style=NameStyle.LOWER_KEBAB,"
                f" extra_in=ExtraForbid()) with Retort(debug_trail={dt})")
        retort = make_retort(desc, lambda: [
            name_mapping(Profile, name_style=NameStyle.CAMEL, alias_style=NameStyle.LOWER_KEBAB, extra_in=ExtraForbid()),
        ], debug_trail=dt)
        expect_load(desc, retort, {"user-name": "u", "email-address": "e", "age": 1}, Profile, Profile("u", "e", 1))
        expect_load(desc, retort, {"userName": "u", "email-address": "e"}, Profile, Profile("u", "e", 0))
        expect_extra_fields_error(desc + " (unknown key 'user_name' must still be rejected)",
                                  retort, {"userName": "u", "emailAddress": "e", "user_name": "x"}, Profile)


run(main)
