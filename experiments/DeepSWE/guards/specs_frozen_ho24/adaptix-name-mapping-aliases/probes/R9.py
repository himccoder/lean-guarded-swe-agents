# R9: under as_list, aliases and alias_style are silently ignored: no error at creation, list loading/dumping unchanged.
from dataclasses import dataclass

from lib import api, expect_load, fail, get_loader_ok, make_retort, run, short


@dataclass
class Pt:
    x_pos: int
    y_pos: int


def main():
    api()
    from adaptix import NameStyle, name_mapping

    configs = [
        ("name_mapping(Pt, as_list=True, aliases={'x_pos': 'x', 'y_pos': ['y', 'yy']})",
         lambda: [name_mapping(Pt, as_list=True, aliases={"x_pos": "x", "y_pos": ["y", "yy"]})]),
        ("name_mapping(Pt, as_list=True, alias_style=[NameStyle.CAMEL, NameStyle.UPPER])",
         lambda: [name_mapping(Pt, as_list=True, alias_style=[NameStyle.CAMEL, NameStyle.UPPER])]),
        ("recipe=[name_mapping(Pt, aliases={'x_pos': 'x'}, alias_style=NameStyle.CAMEL), name_mapping(Pt, as_list=True)]",
         lambda: [name_mapping(Pt, aliases={"x_pos": "x"}, alias_style=NameStyle.CAMEL), name_mapping(Pt, as_list=True)]),
    ]
    for desc, recipe in configs:
        retort = make_retort(desc, recipe)
        get_loader_ok(desc, retort, Pt)
        expect_load(desc, retort, [1, 2], Pt, Pt(1, 2))
        try:
            got = retort.dump(Pt(1, 2))
        except Exception as e:  # noqa: BLE001
            fail(f"{desc}: dump(Pt(1, 2)) raised {short(e)}; expected [1, 2]")
        if got != [1, 2]:
            fail(f"{desc}: dump(Pt(1, 2)) returned {got!r}; expected [1, 2]")


run(main)
