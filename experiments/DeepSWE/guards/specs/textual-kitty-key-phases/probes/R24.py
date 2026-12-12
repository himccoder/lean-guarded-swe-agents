# R24: KittyKeyboardProtocolApp contains a RichLog with id "events".
import asyncio
import sys
from exlib import require_file, import_check

require_file()
status, err = import_check()
if status != "OK":
    print(f"examples/kitty_keyboard_protocol.py: cannot import KittyKeyboardProtocolApp ({status}) {err[:200]}")
    sys.exit(1)
from exlib import load_module
from textual.widgets import RichLog

mod = load_module()


async def main():
    app = mod.KittyKeyboardProtocolApp()
    async with app.run_test(size=(200, 40)) as pilot:
        await pilot.pause()
        try:
            w = app.query_one("#events")
        except Exception as exc:
            return f"app.query_one('#events') failed: {exc!r}"
        if not isinstance(w, RichLog):
            return f"widget #events is a {type(w).__name__}, expected a RichLog"
    return None


try:
    msg = asyncio.run(asyncio.wait_for(main(), 150))
except asyncio.TimeoutError:
    print("probe could not evaluate: app.run_test() timed out")
    sys.exit(2)
except Exception as exc:
    print(f"running KittyKeyboardProtocolApp under App.run_test() raised {exc!r}")
    sys.exit(1)
if msg:
    print(msg)
    sys.exit(1)
sys.exit(0)
