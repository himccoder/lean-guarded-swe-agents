# R14: the INPUT JSON schema of a model lists every alias (explicit and generated) as an additional property typed
# like its field; the primary-key properties stay.
from dataclasses import dataclass

from lib import api, fail, make_retort, run, short


@dataclass
class Item:
    item_id: int
    title: str
    view_count: int = 0


def object_props(schema, primary):
    for d in [schema, *schema.get("$defs", {}).values()]:
        if isinstance(d, dict) and isinstance(d.get("properties"), dict) and primary in d["properties"]:
            return d["properties"]
    return None


def main():
    api()
    from adaptix import NameStyle, name_mapping
    try:
        from adaptix._internal.definitions import Direction
        from adaptix._internal.morphing.facade.func import generate_json_schema
    except ImportError as e:
        raise RuntimeError(f"json schema API not importable: {e}")

    configs = [
        ("name_mapping(Item, aliases={'item_id': 'id', 'title': ['name', 'label']}, alias_style=NameStyle.CAMEL)",
         lambda: [name_mapping(Item, aliases={"item_id": "id", "title": ["name", "label"]}, alias_style=NameStyle.CAMEL)],
         {"item_id": ["id", "itemId"], "title": ["name", "label"], "view_count": ["viewCount"]}),
        ("name_mapping(Item, name_style=NameStyle.UPPER, aliases={'item_id': 'id'})",
         lambda: [name_mapping(Item, name_style=NameStyle.UPPER, aliases={"item_id": "id"})],
         {"ITEMID": ["id"], "TITLE": [], "VIEWCOUNT": []}),
    ]
    for desc, recipe, expected in configs:
        retort = make_retort(desc, recipe)
        try:
            schema = generate_json_schema(retort, Item, direction=Direction.INPUT)
        except Exception as e:  # noqa: BLE001
            fail(f"{desc}: generate_json_schema(retort, Item, direction=Direction.INPUT) raised {short(e)}")
        first = next(iter(expected))
        props = object_props(schema, first)
        if props is None:
            fail(f"{desc}: INPUT JSON schema has no object with property {first!r}: {schema!r}"[:400])
        for primary, alias_keys in expected.items():
            if primary not in props:
                fail(f"{desc}: INPUT JSON schema properties {sorted(props)} lack primary key {primary!r}")
            p_type = props[primary].get("type") if isinstance(props[primary], dict) else None
            for alias in alias_keys:
                if alias not in props:
                    fail(f"{desc}: INPUT JSON schema properties {sorted(props)} lack alias {alias!r} of {primary!r}")
                a = props[alias]
                if not isinstance(a, dict) or a.get("type") is None or a.get("type") != p_type:
                    fail(f"{desc}: INPUT JSON schema property {alias!r} is {a!r}; expected it typed like"
                         f" {primary!r} (type {p_type!r})")


run(main)
