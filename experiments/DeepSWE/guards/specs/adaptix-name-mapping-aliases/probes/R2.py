# R2: aliases / alias_style are load-only: dumping and the OUTPUT JSON schema are unchanged.
from dataclasses import dataclass

from lib import api, fail, make_retort, run, short


@dataclass
class Item:
    item_id: int
    title: str
    price: int = 0


def main():
    api()
    from adaptix import NameStyle, name_mapping

    configs = [
        ("name_mapping(Item, aliases={'item_id': 'id', 'title': ['name', 'label']})",
         lambda: [name_mapping(Item, aliases={"item_id": "id", "title": ["name", "label"]})],
         {"item_id": 1, "title": "t", "price": 3}),
        ("name_mapping(Item, alias_style=NameStyle.CAMEL)",
         lambda: [name_mapping(Item, alias_style=NameStyle.CAMEL)],
         {"item_id": 1, "title": "t", "price": 3}),
        ("name_mapping(Item, name_style=NameStyle.UPPER, aliases={'item_id': 'id'}, alias_style=[NameStyle.CAMEL])",
         lambda: [name_mapping(Item, name_style=NameStyle.UPPER, aliases={"item_id": "id"}, alias_style=[NameStyle.CAMEL])],
         {"ITEMID": 1, "TITLE": "t", "PRICE": 3}),
    ]
    for desc, recipe, expected in configs:
        retort = make_retort(desc, recipe)
        try:
            got = retort.dump(Item(1, "t", 3))
        except Exception as e:  # noqa: BLE001
            fail(f"{desc}: dump(Item(1, 't', 3)) raised {short(e)}; expected {expected!r}")
        if got != expected:
            fail(f"{desc}: dump(Item(1, 't', 3)) returned {got!r}; expected {expected!r} (aliases are load-only)")

        try:
            from adaptix._internal.definitions import Direction
            from adaptix._internal.morphing.facade.func import generate_json_schema
        except ImportError as e:
            raise RuntimeError(f"json schema API not importable: {e}")
        try:
            schema = generate_json_schema(retort, Item, direction=Direction.OUTPUT)
        except Exception as e:  # noqa: BLE001
            fail(f"{desc}: generate_json_schema(retort, Item, direction=Direction.OUTPUT) raised {short(e)}")
        props = set()
        for d in list(schema.get("$defs", {}).values()) + [schema]:
            if isinstance(d, dict) and isinstance(d.get("properties"), dict):
                props |= set(d["properties"])
        if props != set(expected):
            fail(f"{desc}: OUTPUT JSON schema properties are {sorted(props)}; expected {sorted(expected)} (aliases are load-only)")


run(main)
