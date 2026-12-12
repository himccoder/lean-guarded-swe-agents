# R1: aliases (field id -> str or iterable of str) are accepted by name_mapping; loading resolves a field
# from its primary key, else from any of its aliases; absent everywhere -> default / load error.
from dataclasses import dataclass

from lib import api, expect_load, expect_load_error, make_retort, run


@dataclass
class Item:
    item_id: int
    title: str
    price: int = 0


def main():
    api()
    from adaptix import DebugTrail, name_mapping

    aliases = {"item_id": "id", "title": ["name", "label"], "price": ("cost",)}
    desc0 = "name_mapping(Item, aliases={'item_id': 'id', 'title': ['name', 'label'], 'price': ('cost',)})"
    for dt in (DebugTrail.ALL, DebugTrail.FIRST, DebugTrail.DISABLE):
        desc = f"{desc0} with Retort(debug_trail={dt})"
        retort = make_retort(desc, lambda: [name_mapping(Item, aliases=aliases)], debug_trail=dt)
        cases = [
            ({"item_id": 1, "title": "t", "price": 3}, Item(1, "t", 3)),
            ({"item_id": 1, "title": "t"}, Item(1, "t", 0)),
            ({"id": 2, "name": "n", "cost": 4}, Item(2, "n", 4)),
            ({"id": 3, "label": "l"}, Item(3, "l", 0)),
            ({"item_id": 4, "label": "l", "price": 5}, Item(4, "l", 5)),
            ({"id": 5, "title": "t", "cost": 6}, Item(5, "t", 6)),
        ]
        for data, expected in cases:
            expect_load(desc, retort, data, Item, expected)
        # required field present under no key at all -> still a load error
        expect_load_error(desc, retort, {"name": "n"}, Item)


run(main)
