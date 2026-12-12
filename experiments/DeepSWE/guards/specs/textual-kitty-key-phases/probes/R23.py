# R23: examples/kitty_keyboard_protocol.py exists, defines KittyKeyboardProtocolApp (a textual App subclass)
#      and has a guarded entrypoint (importing the module does not run the app).
import re
import sys
from exlib import PATH, require_file, import_check

require_file()
src = open(PATH, encoding="utf-8").read()
problems = []
if not re.search(r"""if\s+__name__\s*==\s*['"]__main__['"]\s*:""", src):
    problems.append("no `if __name__ == \"__main__\":` guard around the entrypoint")
status, err = import_check()
if status == "TIMEOUT":
    problems.append("importing the module (not as __main__) did not finish within 120 s; the app must only run under the __main__ guard")
elif status == "NOCLASS":
    problems.append("module defines no KittyKeyboardProtocolApp")
elif status == "NOTAPP":
    problems.append("KittyKeyboardProtocolApp is not a subclass of textual.app.App")
elif status != "OK":
    problems.append(f"importing the module failed ({status}): {err[:200]}")
if problems:
    print("examples/kitty_keyboard_protocol.py: " + "; ".join(problems))
    sys.exit(1)
sys.exit(0)
