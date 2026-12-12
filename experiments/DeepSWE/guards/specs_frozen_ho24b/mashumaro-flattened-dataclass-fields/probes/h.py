"""Shared helpers for guard probes (python)."""
import sys
import traceback


def need(msg):
    """Scenario could not be built: no information."""
    print("probe could not build its scenario: " + str(msg)[:400])
    sys.exit(2)


def violated(*lines):
    for l in lines[:5]:
        print(str(l)[:400])
    sys.exit(1)


def passed():
    sys.exit(0)


def imports():
    try:
        import mashumaro  # noqa
        from mashumaro import DataClassDictMixin, field_options  # noqa
        from mashumaro.config import BaseConfig  # noqa
    except Exception as e:  # noqa
        violated("cannot import mashumaro: %r" % (e,))


def build(fn, what):
    """Run a function that defines classes using only PRE-EXISTING features.
    Failure -> exit 2 (scenario problem)."""
    try:
        return fn()
    except Exception as e:  # noqa
        need("%s failed: %r" % (what, e))


def build_flat(fn, what):
    """Define classes that use flatten. An exception here means the feature
    misbehaves on a pinned valid input -> violation."""
    try:
        return fn()
    except Exception as e:  # noqa
        violated("defining %s raised %s: %s" % (what, type(e).__name__, e))


def expect_eq(label, got, want):
    if got != want:
        violated("%s: expected %r, got %r" % (label, want, got))


def call(label, fn):
    try:
        return fn()
    except Exception as e:  # noqa
        violated("%s raised %s: %s" % (label, type(e).__name__, str(e)[:200]))


def rejects(label, define):
    """`define` creates a class that the text says must be rejected at class
    creation. Violation if it is created without error."""
    try:
        define()
    except Exception:  # noqa
        return
    violated("%s: class creation should raise an error but succeeded" % label)


def accepts(label, define):
    try:
        return define()
    except Exception as e:  # noqa
        violated("%s: class creation should succeed but raised %s: %s"
                 % (label, type(e).__name__, str(e)[:200]))
