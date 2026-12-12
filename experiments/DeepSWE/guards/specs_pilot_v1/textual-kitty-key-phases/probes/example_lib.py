"""Helpers for the probes of examples/kitty_keyboard_protocol.py."""
import ast
import importlib.util
import os
import signal
import sys

from guardlib import fail, unknown

PATH = "/app/examples/kitty_keyboard_protocol.py"


def require_file():
    if not os.path.isfile(PATH):
        fail("examples/kitty_keyboard_protocol.py does not exist (the task asks to add it)")


def load_module():
    """Import the example under a non-__main__ name (a guarded entrypoint must not start the app)."""
    require_file()
    sys.path.insert(0, "/app/examples")

    def on_alarm(signum, frame):
        raise TimeoutError

    signal.signal(signal.SIGALRM, on_alarm)
    signal.alarm(60)
    try:
        spec = importlib.util.spec_from_file_location("guard_kitty_keyboard_protocol", PATH)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
    except TimeoutError:
        unknown("importing examples/kitty_keyboard_protocol.py did not return within 60 s "
                "(does it start the app at import time?)")
    except SystemExit as exc:
        fail(f"importing examples/kitty_keyboard_protocol.py (not as __main__) raised SystemExit({exc.code}); "
             f"the app entrypoint must be guarded")
    except Exception as exc:
        fail(f"importing examples/kitty_keyboard_protocol.py raised {type(exc).__name__}: {exc}")
    finally:
        signal.alarm(0)
    return mod


def app_class(mod):
    from textual.app import App

    cls = getattr(mod, "KittyKeyboardProtocolApp", None)
    if cls is None:
        fail("examples/kitty_keyboard_protocol.py defines no KittyKeyboardProtocolApp")
    if not (isinstance(cls, type) and issubclass(cls, App)):
        fail(f"KittyKeyboardProtocolApp in examples/kitty_keyboard_protocol.py is not a textual App subclass: {cls!r}")
    return cls


def parse_tree():
    require_file()
    try:
        with open(PATH, encoding="utf-8") as f:
            return ast.parse(f.read())
    except SyntaxError as exc:
        fail(f"examples/kitty_keyboard_protocol.py has a syntax error: {exc}")


def make_app(cls):
    try:
        return cls()
    except Exception as exc:
        fail(f"KittyKeyboardProtocolApp() raised {type(exc).__name__}: {exc}")


def strip_text(strip) -> str:
    return "".join(segment.text for segment in strip)
