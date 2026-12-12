# R25: the example logs key events to RichLog#events with literal `phase=<phase>` and `character=<repr(character)>`.
import asyncio
import io
import sys
from exlib import require_file, import_check

require_file()
status, err = import_check()
if status != "OK":
    print(f"examples/kitty_keyboard_protocol.py: cannot import KittyKeyboardProtocolApp ({status}) {err[:200]}")
    sys.exit(1)
from exlib import load_module
from rich.console import Console
from rich.text import Text
from textual.widgets import RichLog

captured = []
_orig_write = RichLog.write


def _texts(content):
    out = []
    if isinstance(content, str):
        out.append(content)
        try:
            out.append(Text.from_markup(content).plain)
        except Exception:
            pass
    elif isinstance(content, Text):
        out.append(content.plain)
    else:
        try:
            buf = io.StringIO()
            Console(file=buf, width=400, color_system=None, legacy_windows=False).print(content)
            out.append(buf.getvalue())
        except Exception:
            out.append(str(content))
    return out


def _spy(self, content, *args, **kwargs):
    if getattr(self, "id", None) == "events":
        captured.extend(_texts(content))
    return _orig_write(self, content, *args, **kwargs)


RichLog.write = _spy
mod = load_module()


async def main():
    app = mod.KittyKeyboardProtocolApp()
    async with app.run_test(size=(400, 60)) as pilot:
        await pilot.pause()
        results = {}
        for key, needles in (("a", ("phase=press", "character='a'")), ("f5", ("phase=press", "character=None"))):
            start = len(captured)
            await pilot.press(key)
            await pilot.pause()
            await pilot.pause()
            texts = list(captured[start:])
            try:
                log = app.query_one("#events", RichLog)
                texts.append("\n".join(getattr(s, "text", "").rstrip() for s in log.lines))
            except Exception:
                pass
            results[key] = (texts, needles)
        return results


try:
    results = asyncio.run(asyncio.wait_for(main(), 150))
except asyncio.TimeoutError:
    print("probe could not evaluate: app.run_test() timed out")
    sys.exit(2)
except Exception as exc:
    print(f"running KittyKeyboardProtocolApp and pressing keys raised {exc!r}")
    sys.exit(1)
bad = []
for key, (texts, needles) in results.items():
    for needle in needles:
        if not any(needle in t for t in texts):
            sample = next((t for t in reversed(texts) if t.strip()), "<nothing logged>")
            bad.append(f"after pilot.press({key!r}) no RichLog#events line contains {needle!r}; last logged: {sample.strip()[-160:]!r}")
if bad:
    print(f"{len(bad)} violation(s):")
    for b in bad[:4]:
        print("  " + b)
    sys.exit(1)
sys.exit(0)
