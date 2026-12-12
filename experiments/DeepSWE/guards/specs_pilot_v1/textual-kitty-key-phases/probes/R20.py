# R20: the example app contains a RichLog with id "events".
import asyncio

from example_lib import app_class, load_module, make_app
from guardlib import fail, unknown

cls = app_class(load_module())


async def main():
    from textual.widgets import RichLog

    app = make_app(cls)
    try:
        async with app.run_test(size=(200, 50)) as pilot:
            await pilot.pause()
            found = app.screen.query("#events")
            if not found:
                return "no widget with id 'events' in the running KittyKeyboardProtocolApp"
            widget = found.first()
            if not isinstance(widget, RichLog):
                return f"the widget with id 'events' is a {type(widget).__name__}, expected a RichLog"
    except Exception as exc:
        return f"running KittyKeyboardProtocolApp under App.run_test raised {type(exc).__name__}: {exc}"
    return None


problem = asyncio.run(main())
if problem:
    fail(problem)
