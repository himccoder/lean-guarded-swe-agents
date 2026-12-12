import sys, os
sys.path.insert(0, os.path.dirname(__file__))
from cases import *

CG = '{"collapseGroups": true}'
which = sys.argv[1]
ok, err = built()

if which == "R0":
    if not ok:
        print("the working tree does not build (cargo test -p oxvg_optimiser): " + err)
        sys.exit(1)
    root, txt = run(CG, H + "<style>g > path{fill:red}</style><g>" + P + "</g></svg>")
    if root is None:
        print("optimising a document with collapseGroups failed: " + txt)
        sys.exit(1)
    msg = parent_is_g("path")(root)
    if msg:
        print("stylesheet `g > path{fill:red}`, `<g><path/></g>`, collapseGroups -> %s (the rule matched before). Output: %s" % (msg, txt[:250]))
        sys.exit(1)
    sys.exit(0)

if not ok:
    print("working tree does not build: " + err[:300])
    sys.exit(2)

if which == "R1a":
    cases = [
        ("child", "g > path{fill:red}", "<g>" + P + "</g>", parent_is_g("path")),
        ("child, group with two children", "g > path{fill:red}", "<g>" + P + C + "</g>", parent_is_g("path")),
        ("descendant", "g path{fill:red}", "<g>" + P + "</g>", desc_of_g("path")),
        ("adjacent sibling", "g + path{fill:red}", "<g>" + C + "</g>" + P, g_then("path")),
        ("general sibling", "g ~ path{fill:red}", "<g>" + C + "</g>" + C + P, g_then("path", adjacent=False)),
        ("group is the later sibling", "path + g{opacity:.5}", P + "<g>" + C + "</g>", tag_then_g("path")),
        ("group with attribute, child combinator", "g > path{fill:red}", '<g fill="blue">' + P + "</g>", parent_is_g("path")),
    ]
    f, e = run_cases(cases, CG)
    finish(f, e, "collapseGroups removed a <g> that structural selectors depend on")

if which == "R1b":
    cases = [
        ("first-child", "g:first-child{opacity:.5}", "@@<g>" + P + "</g>" + P + "@@CSS@@", g_at(1)),
        ("nth-child(2)", "g:nth-child(2){opacity:.5}", "@@" + P + "<g>" + C + "</g>@@CSS@@", g_at(2)),
        ("last-child", "g:last-child{opacity:.5}", "@@" + P + "<g>" + C + "</g>@@CSS@@", g_at(2)),
        ("only-child", "symbol > g:only-child{opacity:.5}", '<symbol id="s"><g>' + P + "</g></symbol>", only_child_g_in("symbol")),
    ]
    f, e = run_cases(cases, CG)
    finish(f, e, "collapseGroups flattened a <g> that is the target of a structural selector")

if which == "R1c":
    cases = [
        ("nested groups, g > g > path", "g > g > path{fill:red}", "<g><g>" + P + "</g></g>", parent_is_g("path", 2)),
        ("nested groups, g > g + path", "g > g + path{fill:red}", "<g><g>" + C + "</g>" + P + "</g>", g_then("path")),
        ("nested, group with attrs", "g > g > path{fill:red}", '<g fill="blue"><g stroke="red">' + P + "</g></g>", parent_is_g("path", 2)),
    ]
    f, e = run_cases(cases, CG)
    finish(f, e, "evidence erased by an earlier flatten within the same pass")

if which == "R2":
    cases = [
        ("child", "g > path{fill:red}", "<g>" + P + "</g>", parent_is_g("path"), None, True),
        ("descendant", "g path{fill:red}", "<g>" + P + "</g>", desc_of_g("path"), None, True),
        ("adjacent sibling", "g + path{fill:red}", "<g>" + C + "</g>" + P, g_then("path"), None, True),
        ("first-child", "g:first-child{opacity:.5}", "@@<g>" + C + "</g>" + P + "@@CSS@@", g_at(1), None, True),
        ("nested", "g > g > path{fill:red}", "<g><g>" + P + "</g></g>", parent_is_g("path", 2), None, True),
        ("attrs on group", "g > path{fill:red}", '<g fill="blue">' + P + "</g>", parent_is_g("path"), None, True),
    ]
    f, e = run_cases(cases, "")
    finish(f, e, "default optimiser pipeline (Jobs::default) broke selector matching")

if which == "R3":
    cases = [
        ("no stylesheet", "", "<g>" + P + "</g>", no_g),
        ("class selector only", ".foo{fill:red}", "<g>" + P + "</g>", no_g),
        ("type selector only", "path{stroke:blue}", "<g>" + P + "</g>", no_g),
        ("child selector, other child type", "g > circle{fill:red}", "<g>" + P + "</g>", no_g),
        ("sibling selector, no such sibling", "g + circle{fill:red}", "<g>" + P + "</g>" + P, no_g),
    ]
    f, e = run_cases(cases, CG)
    finish(f, e, "collapseGroups no longer optimises groups that no selector involves")

if which == "R4":
    cases = [("mixed", "g > circle{fill:red}", "<g>" + C + "</g><g>" + P + "</g>", mixed)]
    f, e = run_cases(cases, CG)
    finish(f, e, "only the implicated group should be kept")

if which == "R5":
    def kept(root):
        return g_then("path")(root)
    cases = [("empty g before path", "g + path{fill:red}", "<g/>" + P, kept)]
    f, e = run_cases(cases, '{"removeEmptyContainers": true}')
    finish(f, e, "removeEmptyContainers removed an empty <g> that a sibling selector depends on")
