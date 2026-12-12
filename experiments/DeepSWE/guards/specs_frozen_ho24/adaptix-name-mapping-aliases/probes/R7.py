# R7: under ExtraCollect (extra_in='<field>'), alias keys (explicit and generated) are recognized and never
# collected into the extra data; truly unknown keys still are.
from dataclasses import dataclass

from lib import api, expect_load, make_retort, run


@dataclass
class Rec:
    rec_id: int
    extra: dict
    note: str = ""
    view_count: int = 0


def main():
    api()
    from adaptix import DebugTrail, NameStyle, name_mapping

    aliases = {"rec_id": "id", "note": ["memo", "comment"]}
    for dt in (DebugTrail.ALL, DebugTrail.FIRST, DebugTrail.DISABLE):
        desc = f"name_mapping(Rec, aliases={aliases!r}, extra_in='extra') with Retort(debug_trail={dt})"
        retort = make_retort(desc, lambda: [name_mapping(Rec, aliases=aliases, extra_in="extra")], debug_trail=dt)
        expect_load(desc, retort, {"id": 1, "memo": "m", "other": 5}, Rec, Rec(1, {"other": 5}, "m"))
        expect_load(desc, retort, {"rec_id": 1, "comment": "c"}, Rec, Rec(1, {}, "c"))
        expect_load(desc, retort, {"id": 2, "note": "n", "view_count": 3}, Rec, Rec(2, {}, "n", 3))

        desc = f"name_mapping(Rec, alias_style=NameStyle.CAMEL, extra_in='extra') with Retort(debug_trail={dt})"
        retort = make_retort(desc, lambda: [
            name_mapping(Rec, alias_style=NameStyle.CAMEL, extra_in="extra"),
        ], debug_trail=dt)
        expect_load(desc, retort, {"recId": 1, "viewCount": 7, "q": 1}, Rec, Rec(1, {"q": 1}, "", 7))
        expect_load(desc, retort, {"rec_id": 1, "note": "n"}, Rec, Rec(1, {}, "n", 0))


run(main)
