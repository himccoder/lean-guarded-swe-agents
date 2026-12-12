"""Helpers for the examples/kitty_keyboard_protocol.py probes."""
import os
import re
import subprocess
import sys

PATH = "/app/examples/kitty_keyboard_protocol.py"

IMPORT_SNIPPET = r'''
import importlib.util, sys
spec = importlib.util.spec_from_file_location("guard_kitty_example", sys.argv[1])
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)
from textual.app import App
cls = getattr(mod, "KittyKeyboardProtocolApp", None)
if cls is None:
    print("NOCLASS")
elif not (isinstance(cls, type) and issubclass(cls, App)):
    print("NOTAPP")
else:
    print("OK")
'''


def require_file():
    if not os.path.isfile(PATH):
        print("examples/kitty_keyboard_protocol.py does not exist")
        sys.exit(1)


def import_check():
    """Import the example under a non-__main__ name in a subprocess (it must not start the app)."""
    try:
        r = subprocess.run([sys.executable, "-c", IMPORT_SNIPPET, PATH], capture_output=True, text=True,
                           timeout=120, stdin=subprocess.DEVNULL, cwd="/app/examples")
    except subprocess.TimeoutExpired:
        return "TIMEOUT", ""
    out = r.stdout.strip().splitlines()
    return (out[-1] if out else f"EXIT{r.returncode}"), (r.stderr.strip().splitlines() or [""])[-1]


def load_module():
    import importlib.util
    spec = importlib.util.spec_from_file_location("guard_kitty_example", PATH)
    mod = importlib.util.module_from_spec(spec)
    sys.path.insert(0, "/app/examples")
    spec.loader.exec_module(mod)
    return mod
