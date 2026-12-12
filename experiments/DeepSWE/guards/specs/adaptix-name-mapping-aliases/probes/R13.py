# R13: the error trail (adaptix.struct_trail.get_trail) of a field-level load error names the key actually used in the
# input (the alias when loaded via an alias, the primary key otherwise), with debug_trail ALL and FIRST.
from dataclasses import dataclass

from lib import api, fail, iter_tree, load_raises, make_retort, run, short


@dataclass
class Item:
    item_id: int
    title: str
    view_count: int = 0


@dataclass
class Outer:
    item: Item


def trails(e):
    from adaptix.load_error import TypeLoadError
    return [list(t) for sub, t in iter_tree(e) if isinstance(sub, TypeLoadError)]


def main():
    api()
    from adaptix import DebugTrail, NameStyle, name_mapping

    aliases = {"item_id": "id", "title": ["name", "label"]}
    cases = [
        ({"id": "bad", "title": "t"}, ["id"]),
        ({"item_id": 1, "label": 5}, ["label"]),
        ({"item_id": 1, "name": 5}, ["name"]),
        ({"item_id": "bad", "title": "t"}, ["item_id"]),
        ({"item_id": 1, "title": "t", "viewCount": "bad"}, ["viewCount"]),
    ]
    for dt in (DebugTrail.ALL, DebugTrail.FIRST):
        desc = f"name_mapping(Item, aliases={aliases!r}, alias_style=NameStyle.CAMEL) with Retort(debug_trail={dt})"
        retort = make_retort(desc, lambda: [name_mapping(Item, aliases=aliases, alias_style=NameStyle.CAMEL)],
                             debug_trail=dt)
        for data, expected in cases:
            e = load_raises(desc, retort, data, Item)
            got = trails(e)
            if expected not in got:
                fail(f"{desc}: load({data!r}) -> TypeLoadError trail(s) {got}; expected trail {expected}"
                     f" (the key actually present in the input); raised {short(e)}")

        e = load_raises(desc, retort, {"item": {"id": "bad", "title": "t"}}, Outer)
        got = trails(e)
        if ["item", "id"] not in got:
            fail(f"{desc}: load({{'item': {{'id': 'bad', 'title': 't'}}}}, Outer) -> TypeLoadError trail(s) {got};"
                 " expected trail ['item', 'id']")


run(main)
