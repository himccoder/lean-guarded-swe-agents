"""DSL probes: .defer() on DSLFragment / DSLFragmentSpread, .stream() on list fields.

Usage: python dsl_probe.py <RID>
The return value of .defer()/.stream() is what gets selected, so both "mutate and
return self" and "return a new selectable" implementations are accepted.
"""

import sys
import traceback

from graphql import (
    FieldNode,
    FragmentDefinitionNode,
    FragmentSpreadNode,
    InlineFragmentNode,
    OperationDefinitionNode,
    build_schema,
    print_ast,
    validate,
    value_from_ast_untyped,
)

try:
    from gql.dsl import DSLFragment, DSLQuery, DSLSchema, dsl_gql
except Exception as _e:  # the agent's change broke the DSL module
    print(f"importing gql.dsl failed: {type(_e).__name__}: {_e}")
    sys.exit(1)

SDL = """
directive @defer(if: Boolean! = true, label: String) on FRAGMENT_SPREAD | INLINE_FRAGMENT
directive @stream(if: Boolean! = true, label: String, initialCount: Int = 0) on FIELD

type Query {
  hero: Character
  villain: Character
}

type Character {
  id: ID!
  name: String
  friends(first: Int): [Character]
  tags: [String!]!
}
"""

SCHEMA = build_schema(SDL)


class V(Exception):
    pass


def ds():
    return DSLSchema(SCHEMA)


def call(desc, fn):
    """Call agent-facing API; AttributeError for the named method => violation."""
    try:
        return fn()
    except Exception as e:
        raise V(f"{desc} raised {type(e).__name__}: {str(e)[:200]}")


def dirs(node):
    out = {}
    for d in node.directives or ():
        args = {a.name.value: value_from_ast_untyped(a.value) for a in d.arguments or ()}
        out.setdefault(d.name.value, []).append(args)
    return out


def walk(doc):
    """Yield (path, node) for every selection in operations, plus fragment defs."""
    res = []

    def rec(sel_set, path):
        for s in (sel_set.selections if sel_set else ()):
            if isinstance(s, FieldNode):
                key = s.alias.value if s.alias else s.name.value
                p = path + [key]
                res.append((tuple(p), s))
                rec(s.selection_set, p)
            elif isinstance(s, FragmentSpreadNode):
                res.append((tuple(path + ["..." + s.name.value]), s))
            elif isinstance(s, InlineFragmentNode):
                res.append((tuple(path + ["...inline"]), s))
                rec(s.selection_set, path + ["...inline"])

    for d in doc.definitions:
        if isinstance(d, OperationDefinitionNode):
            rec(d.selection_set, [])
        elif isinstance(d, FragmentDefinitionNode):
            res.append((("fragment", d.name.value), d))
            rec(d.selection_set, ["fragment:" + d.name.value])
    return res


def find(doc, path):
    for p, n in walk(doc):
        if p == tuple(path):
            return n
    return None


def build(desc, fn):
    req = call(desc, fn)
    doc = getattr(req, "document", req)
    return doc, print_ast(doc).replace("\n", " ")


def validity(doc, printed, ctx):
    errs = validate(SCHEMA, doc)
    if errs:
        return [f"{ctx}: generated query is not valid GraphQL: {errs[0].message} -- query: {printed[:300]}"]
    return []


def check_defer_spread(doc, printed, path, ctx, label=None):
    node = find(doc, path)
    if node is None:
        return [f"{ctx}: no fragment spread at {'.'.join(path)} in {printed[:300]}"]
    d = dirs(node).get("defer")
    if not d:
        return [f"{ctx}: expected @defer on the spread {'.'.join(path)}; got {printed[:300]}"]
    if label is None:
        if d[0].get("label") is not None:
            return [f"{ctx}: no label given but @defer has label {d[0].get('label')!r}"]
    elif d[0].get("label") != label:
        return [f"{ctx}: expected @defer(label: {label!r}); got args {d[0]} in {printed[:300]}"]
    return []


def frag_def_has_no_defer(doc, name, printed, ctx):
    node = find(doc, ("fragment", name))
    if node is not None and "defer" in dirs(node):
        return [f"{ctx}: @defer was put on the fragment definition (invalid location); it belongs on the spread: {printed[:300]}"]
    return []


# ---------------------------------------------------------------- defer


def r26():
    s = ds()
    frag = DSLFragment("HeroName").on(s.Character).select(s.Character.name)
    deferred = call("DSLFragment.defer()", lambda: frag.defer())
    doc, printed = build(
        "dsl_gql with a deferred DSLFragment",
        lambda: dsl_gql(frag, DSLQuery(s.Query.hero.select(s.Character.id, deferred))),
    )
    ctx = "DSLFragment.defer()"
    return (
        check_defer_spread(doc, printed, ["hero", "...HeroName"], ctx)
        + frag_def_has_no_defer(doc, "HeroName", printed, ctx)
        + validity(doc, printed, ctx)
    )


def r27():
    s = ds()
    frag = DSLFragment("HeroName").on(s.Character).select(s.Character.name)
    spread = call("DSLFragmentSpread.defer()", lambda: frag.spread().defer())
    doc, printed = build(
        "dsl_gql with a deferred DSLFragmentSpread",
        lambda: dsl_gql(frag, DSLQuery(s.Query.hero.select(s.Character.id, spread))),
    )
    ctx = "DSLFragment.spread().defer()"
    return (
        check_defer_spread(doc, printed, ["hero", "...HeroName"], ctx)
        + frag_def_has_no_defer(doc, "HeroName", printed, ctx)
        + validity(doc, printed, ctx)
    )


def r28():
    s = ds()
    frag = DSLFragment("HeroName").on(s.Character).select(s.Character.name)
    spread = call("DSLFragmentSpread.defer()", lambda: frag.spread().defer())
    doc, printed = build(
        "dsl_gql",
        lambda: dsl_gql(
            frag,
            DSLQuery(s.Query.hero.select(spread), s.Query.villain.select(frag)),
        ),
    )
    ctx = "frag.spread().defer() used in hero, plain frag in villain"
    fails = check_defer_spread(doc, printed, ["hero", "...HeroName"], ctx)
    plain = find(doc, ["villain", "...HeroName"])
    if plain is None:
        fails.append(f"{ctx}: villain lost its ...HeroName spread: {printed[:300]}")
    elif "defer" in dirs(plain):
        fails.append(
            f"{ctx}: deferring one DSLFragmentSpread also deferred the plain fragment "
            f"usage under villain: {printed[:300]}"
        )
    return fails + validity(doc, printed, ctx)


def r29():
    fails = []
    s = ds()
    frag = DSLFragment("HeroName").on(s.Character).select(s.Character.name)
    d1 = call('DSLFragment.defer(label="slow")', lambda: frag.defer(label="slow"))
    doc, printed = build("dsl_gql", lambda: dsl_gql(frag, DSLQuery(s.Query.hero.select(d1))))
    fails += check_defer_spread(doc, printed, ["hero", "...HeroName"], 'DSLFragment.defer(label="slow")', "slow")
    s = ds()
    frag2 = DSLFragment("HeroId").on(s.Character).select(s.Character.id)
    d2 = call('DSLFragmentSpread.defer(label="later")', lambda: frag2.spread().defer(label="later"))
    doc, printed = build("dsl_gql", lambda: dsl_gql(frag2, DSLQuery(s.Query.hero.select(d2))))
    fails += check_defer_spread(doc, printed, ["hero", "...HeroId"], 'DSLFragmentSpread.defer(label="later")', "later")
    return fails + validity(doc, printed, "defer(label=...)")


def r30():
    fails = []
    for order in ("directives-then-defer", "defer-then-directives"):
        s = ds()
        frag = DSLFragment("HeroName").on(s.Character).select(s.Character.name)
        inc = s("@include")(**{"if": True})
        if order == "directives-then-defer":
            sp = call("spread().directives(@include).defer()", lambda: frag.spread().directives(inc).defer())
        else:
            sp = call("spread().defer().directives(@include)", lambda: frag.spread().defer().directives(inc))
        doc, printed = build("dsl_gql", lambda: dsl_gql(frag, DSLQuery(s.Query.hero.select(sp))))
        node = find(doc, ["hero", "...HeroName"])
        got = dirs(node) if node is not None else {}
        if "defer" not in got or "include" not in got:
            fails.append(
                f"{order}: expected the spread to carry both @include and @defer; got "
                f"{sorted(got)} in {printed[:250]}"
            )
        fails += validity(doc, printed, order)
    return fails


# ---------------------------------------------------------------- stream


def stream_args(doc, printed, path, ctx):
    node = find(doc, path)
    if node is None:
        raise V(f"{ctx}: field {'.'.join(path)} missing from {printed[:300]}")
    d = dirs(node).get("stream")
    if not d:
        raise V(f"{ctx}: expected @stream on {'.'.join(path)}; got {printed[:300]}")
    return d[0], node


def r31():
    fails = []
    s = ds()
    f = call("DSLField.stream() on friends: [Character]", lambda: s.Character.friends.stream())
    t = call("DSLField.stream() on tags: [String!]!", lambda: s.Character.tags.stream())
    doc, printed = build(
        "dsl_gql",
        lambda: dsl_gql(DSLQuery(s.Query.hero.select(f.select(s.Character.name), t))),
    )
    for path in (["hero", "friends"], ["hero", "tags"]):
        ctx = f".stream() on {path[-1]}"
        args, _ = stream_args(doc, printed, path, ctx)
        if args.get("initialCount") not in (None, 0):
            fails.append(f"{ctx}: no initial_count given but @stream has initialCount {args.get('initialCount')!r}")
        if args.get("label") is not None:
            fails.append(f"{ctx}: no label given but @stream has label {args.get('label')!r}")
    return fails + validity(doc, printed, ".stream()")


def r32():
    fails = []
    for n in (2, 0):
        s = ds()
        f = call(f"DSLField.stream(initial_count={n})", lambda: s.Character.friends.stream(initial_count=n))
        doc, printed = build("dsl_gql", lambda: dsl_gql(DSLQuery(s.Query.hero.select(f.select(s.Character.name)))))
        args, _ = stream_args(doc, printed, ["hero", "friends"], f"stream(initial_count={n})")
        ok = args.get("initialCount") == n or (n == 0 and args.get("initialCount") is None)
        if not ok:
            fails.append(f"stream(initial_count={n}): @stream args {args}; expected initialCount: {n} -- {printed[:250]}")
        fails += validity(doc, printed, f"stream(initial_count={n})")
    return fails


def r33():
    s = ds()
    f = call('DSLField.stream(label="pals")', lambda: s.Character.friends.stream(label="pals"))
    doc, printed = build("dsl_gql", lambda: dsl_gql(DSLQuery(s.Query.hero.select(f.select(s.Character.name)))))
    args, _ = stream_args(doc, printed, ["hero", "friends"], 'stream(label="pals")')
    fails = []
    if args.get("label") != "pals":
        fails.append(f'stream(label="pals"): @stream args {args}; expected label: "pals" -- {printed[:250]}')
    if args.get("initialCount") not in (None, 0):
        fails.append(f'stream(label="pals"): unexpected initialCount {args.get("initialCount")!r}')
    return fails + validity(doc, printed, "stream(label=...)")


def r34():
    fails = []
    for order in ("stream-first", "stream-last"):
        s = ds()
        inc = s("@include")(**{"if": True})
        if order == "stream-first":
            f = call(
                "friends.stream(label, initial_count).alias().args().directives().select()",
                lambda: s.Character.friends.stream(label="L", initial_count=1)
                .alias("pals")
                .args(first=5)
                .directives(inc)
                .select(s.Character.name),
            )
        else:
            f = call(
                "friends.alias().args().directives().select().stream(label, initial_count)",
                lambda: s.Character.friends.alias("pals")
                .args(first=5)
                .directives(inc)
                .select(s.Character.name)
                .stream(label="L", initial_count=1),
            )
        doc, printed = build("dsl_gql", lambda: dsl_gql(DSLQuery(s.Query.hero.select(f))))
        node = find(doc, ["hero", "pals"])
        if node is None:
            fails.append(f"{order}: aliased field 'pals' missing: {printed[:250]}")
            continue
        got = dirs(node)
        st = (got.get("stream") or [None])[0]
        args = {a.name.value: value_from_ast_untyped(a.value) for a in node.arguments or ()}
        sub = [x.name.value for x in (node.selection_set.selections if node.selection_set else ()) if isinstance(x, FieldNode)]
        if st is None or st.get("label") != "L" or st.get("initialCount") != 1:
            fails.append(f"{order}: expected @stream(label: \"L\", initialCount: 1); got {printed[:250]}")
        if "include" not in got:
            fails.append(f"{order}: @include lost when combined with .stream(): {printed[:250]}")
        if args.get("first") != 5 or sub != ["name"] or node.name.value != "friends":
            fails.append(f"{order}: alias/args/selection lost when combined with .stream(): {printed[:250]}")
        fails += validity(doc, printed, order)
    return fails


def r35():
    s = ds()
    try:
        f = s.Character.name.stream()
        req = dsl_gql(DSLQuery(s.Query.hero.select(f)))
    except AttributeError as e:
        if "stream" in str(e) and "has no attribute" in str(e):
            return ["DSLField has no .stream() method"]
        return []
    except Exception:
        return []
    printed = print_ast(req.document).replace("\n", " ")
    return [
        "DSLField.stream() on the non-list field Character.name was accepted and "
        f"produced {printed[:200]}; expected an error because @stream only applies to list fields"
    ]


SCEN = {
    "R26": r26, "R27": r27, "R28": r28, "R29": r29, "R30": r30,
    "R31": r31, "R32": r32, "R33": r33, "R34": r34, "R35": r35,
}

if __name__ == "__main__":
    try:
        fails = SCEN[sys.argv[1]]()
    except V as v:
        print(str(v)[:600])
        sys.exit(1)
    except Exception:
        print("probe internal error:")
        traceback.print_exc(limit=3, file=sys.stdout)
        sys.exit(2)
    if fails:
        for f in fails[:5]:
            print(f)
        sys.exit(1)
    print("ok")
    sys.exit(0)
