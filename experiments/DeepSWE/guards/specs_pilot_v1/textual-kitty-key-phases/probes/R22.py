# R22: on a key press the example logs a line containing literal phase=<phase> and character=<repr(character)>.
import asyncio

from example_lib import app_class, load_module, make_app, strip_text
from guardlib import fail

cls = app_class(load_module())


async def main():
    from textual.widgets import RichLog

    app = make_app(cls)
    try:
        async with app.run_test(size=(200, 50)) as pilot:
            await pilot.pause()
            found = app.screen.query("#events")
            if not found or not isinstance(found.first(), RichLog):
                return "cannot find the RichLog with id 'events' in KittyKeyboardProtocolApp"
            log = found.first()
            before = len(log.lines)
            await pilot.press("a")
            for _ in range(5):
                await pilot.pause()
            new_lines = [strip_text(s) for s in log.lines[before:]]
    except Exception as exc:
        return f"running KittyKeyboardProtocolApp and pressing 'a' raised {type(exc).__name__}: {exc}"
    joined = "".join(new_lines)
    want = ["phase=press", "character='a'"]
    if not any(all(w in line for w in want) for line in new_lines) and not all(w in joined for w in want):
        shown = " | ".join(line.strip() for line in new_lines[:4]) or "(nothing logged)"
        return (f"after pilot.press('a') the RichLog #events should get a line containing phase=press and "
                f"character='a'; new lines: {shown[:300]}")
    return None


problem = asyncio.run(main())
if problem:
    fail(problem)
