"""Shared helpers for the adaptix-name-mapping-aliases probes.

Exit codes: 0 = requirement holds, 1 = violated (message on stdout), 2 = probe could not evaluate.
"""
import sys
import traceback


class Violation(Exception):
    pass


def fail(msg):
    raise Violation(msg)


def short(e):
    subs = getattr(e, "exceptions", None)
    if subs:
        leaves = []

        def collect(x):
            if getattr(x, "exceptions", None):
                for s in x.exceptions:
                    collect(s)
            else:
                leaves.append(repr(x)[:120])

        collect(e)
        return f"{type(e).__name__}[{', '.join(leaves[:3])}]"[:300]
    text = str(e).strip().splitlines()
    first = text[0] if text else ""
    return f"{type(e).__name__}: {first}"[:220]


def run(fn):
    try:
        fn()
    except Violation as v:
        lines = str(v).splitlines()[:5]
        print("\n".join(line[:400] for line in lines))
        sys.exit(1)
    except SystemExit:
        raise
    except BaseException as e:  # noqa: BLE001
        print(f"probe could not evaluate: {short(e)}")
        traceback.print_exc(file=sys.stderr)
        sys.exit(2)
    sys.exit(0)


def api():
    """Import the public API; a broken `adaptix` import is a violation of the task interface."""
    try:
        import adaptix
        from adaptix import DebugTrail, ExtraForbid, NameStyle, Retort, name_mapping
        from adaptix.load_error import ExtraFieldsLoadError, LoadError
        from adaptix.struct_trail import get_trail
    except Exception as e:  # noqa: BLE001
        fail(f"`import adaptix` / `from adaptix import name_mapping, Retort, ...` failed: {short(e)}")
    return adaptix


def _is_unsupported_kw(e):
    msg = str(e)
    return isinstance(e, TypeError) and "unexpected keyword" in msg and (
        "aliases" in msg or "alias_style" in msg
    )


def make_retort(desc, recipe_factory, **retort_kw):
    """Build Retort(recipe=recipe_factory(), **retort_kw); unsupported aliases/alias_style kw -> violation."""
    from adaptix import Retort
    try:
        recipe = recipe_factory()
        return Retort(recipe=recipe, **retort_kw)
    except Exception as e:  # noqa: BLE001
        if _is_unsupported_kw(e):
            fail(f"{desc}: name_mapping does not accept the parameter: {short(e)}")
        fail(f"{desc}: creating the Retort raised {short(e)} (expected a valid configuration)")


def get_loader_ok(desc, retort, tp):
    try:
        return retort.get_loader(tp)
    except Exception as e:  # noqa: BLE001
        fail(f"{desc}: retort.get_loader({tp.__name__}) raised {short(e)}; expected a valid loader")


def expect_load(desc, retort, data, tp, expected):
    get_loader_ok(desc, retort, tp)
    try:
        got = retort.load(data, tp)
    except Exception as e:  # noqa: BLE001
        fail(f"{desc}: load({data!r}) raised {short(e)}; expected {expected!r}")
    if got != expected:
        fail(f"{desc}: load({data!r}) returned {got!r}; expected {expected!r}")


def iter_tree(e, trail=()):
    """Yield (exception, full_trail) for every exception in an exception (group) tree."""
    from adaptix.struct_trail import get_trail
    full = tuple(trail) + tuple(get_trail(e))
    yield e, full
    for sub in getattr(e, "exceptions", None) or ():
        yield from iter_tree(sub, full)


def load_raises(desc, retort, data, tp):
    """Return the exception raised by retort.load(data, tp); violation if it returns normally."""
    get_loader_ok(desc, retort, tp)
    try:
        got = retort.load(data, tp)
    except Exception as e:  # noqa: BLE001
        return e
    fail(f"{desc}: load({data!r}) returned {got!r}; expected it to raise")


def expect_load_error(desc, retort, data, tp):
    from adaptix.load_error import LoadError
    e = load_raises(desc, retort, data, tp)
    if not any(isinstance(sub, LoadError) for sub, _ in iter_tree(e)):
        fail(f"{desc}: load({data!r}) raised {short(e)}; expected a LoadError")
    return e


def expect_extra_fields_error(desc, retort, data, tp):
    from adaptix.load_error import ExtraFieldsLoadError
    e = load_raises(desc, retort, data, tp)
    if not any(isinstance(sub, ExtraFieldsLoadError) for sub, _ in iter_tree(e)):
        kinds = sorted({type(sub).__name__ for sub, _ in iter_tree(e)})
        fail(
            f"{desc}: load({data!r}) raised {kinds} without ExtraFieldsLoadError;"
            " expected ExtraFieldsLoadError",
        )
    return e


def expect_creation_error(desc, recipe_factory, tp):
    """The configuration must raise at creation (name_mapping(...), Retort(...) or get_loader), not later."""
    from adaptix import Retort
    try:
        retort = Retort(recipe=recipe_factory())
        retort.get_loader(tp)
    except Exception as e:  # noqa: BLE001
        if _is_unsupported_kw(e):
            fail(f"{desc}: name_mapping does not accept the parameter: {short(e)}")
        return e
    fail(f"{desc}: no error was raised by name_mapping(...)/Retort(...)/get_loader({tp.__name__}); expected an error at creation")
