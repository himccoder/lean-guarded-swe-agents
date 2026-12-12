# R21: the example has a guarded entrypoint: a module-level `if __name__ == "__main__":` block, and
# importing it under another name does not start the app.
import ast

from example_lib import load_module, parse_tree
from guardlib import fail


def is_main_guard(test) -> bool:
    if not (isinstance(test, ast.Compare) and len(test.ops) == 1 and isinstance(test.ops[0], ast.Eq)):
        return False
    sides = [test.left, test.comparators[0]]
    names = [s for s in sides if isinstance(s, ast.Name) and s.id == "__name__"]
    consts = [s for s in sides if isinstance(s, ast.Constant) and s.value == "__main__"]
    return bool(names) and bool(consts)


tree = parse_tree()
guards = [n for n in tree.body if isinstance(n, ast.If) and is_main_guard(n.test)]
if not guards:
    fail("examples/kitty_keyboard_protocol.py has no module-level `if __name__ == \"__main__\":` entrypoint guard")
for node in tree.body:
    if isinstance(node, ast.Expr) and isinstance(node.value, ast.Call):
        func = node.value.func
        if isinstance(func, ast.Attribute) and func.attr == "run":
            fail(f"examples/kitty_keyboard_protocol.py line {node.lineno}: calls .run() at module level, "
                 f"outside the __main__ guard")
load_module()  # must return without starting the app
