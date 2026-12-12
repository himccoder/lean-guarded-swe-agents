# R5: when the input holds more than one key of the same field (primary + alias, or two aliases, explicit or
# generated), loading raises ExtraFieldsLoadError (possibly inside an AggregateLoadError), under every extra policy
# and debug_trail mode.
from dataclasses import dataclass, field

from lib import api, expect_extra_fields_error, make_retort, run


@dataclass
class Item:
    item_id: int
    title: str
    price: int = 0


@dataclass
class Rec:
    item_id: int
    extra: dict
    title: str = ""


@dataclass
class Profile:
    user_name: str
    email_address: str


def main():
    api()
    from adaptix import DebugTrail, ExtraForbid, NameStyle, name_mapping

    aliases = {"item_id": "id", "title": ["name", "label"], "price": "cost"}
    item_conflicts = [
        {"item_id": 1, "id": 1, "title": "t"},           # primary + alias (same value)
        {"item_id": 1, "name": "a", "label": "b"},       # two aliases of one field
        {"id": 1, "title": "t", "price": 1, "cost": 2},  # optional field: primary + alias
    ]
    for dt in (DebugTrail.ALL, DebugTrail.FIRST, DebugTrail.DISABLE):
        for extra_desc, extra_kw in (("", {}), (", extra_in=ExtraForbid()", {"extra_in": ExtraForbid()})):
            desc = (f"name_mapping(Item, aliases={aliases!r}{extra_desc}) with Retort(debug_trail={dt})")
            retort = make_retort(desc, lambda: [name_mapping(Item, aliases=aliases, **extra_kw)], debug_trail=dt)
            for data in item_conflicts:
                expect_extra_fields_error(desc, retort, data, Item)

        desc = f"name_mapping(Rec, aliases={{'item_id': 'id', 'title': 'name'}}, extra_in='extra') with Retort(debug_trail={dt})"
        retort = make_retort(
            desc,
            lambda: [name_mapping(Rec, aliases={"item_id": "id", "title": "name"}, extra_in="extra")],
            debug_trail=dt,
        )
        expect_extra_fields_error(desc, retort, {"item_id": 1, "id": 2}, Rec)
        expect_extra_fields_error(desc, retort, {"item_id": 1, "title": "t", "name": "n"}, Rec)

        desc = f"name_mapping(Profile, alias_style=NameStyle.CAMEL) with Retort(debug_trail={dt})"
        retort = make_retort(desc, lambda: [name_mapping(Profile, alias_style=NameStyle.CAMEL)], debug_trail=dt)
        expect_extra_fields_error(desc, retort, {"user_name": "u", "userName": "u", "email_address": "e"}, Profile)


run(main)
