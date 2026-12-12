from lib import *
pos = {
 "call-return-passthrough": ('def ident(x):\n    return x\nt = request.args.get("q")\nos.system(ident(t))\n', "B621"),
 "call-return-built": ('def build(x):\n    return "ls " + x\nt = request.args.get("q")\nc = build(t)\nos.system(c)\n', "B621"),
 "call-builtin-str": ('t = request.args.get("q")\nc = str(t)\nos.system(c)\n', "B621"),
 "nested-closure": ('def outer():\n    t = request.args.get("q")\n    def inner():\n        os.system("ls " + t)\n    inner()\n', "B621"),
 "nested-source-inside": ('def outer():\n    def inner():\n        t = request.args.get("q")\n        os.system("ls " + t)\n    inner()\n', "B621"),
 "function-local": ('def handler():\n    t = request.args.get("q")\n    c = f"ls {t}"\n    os.system(c)\n', "B621"),
}
neg = {
 "call-untainted-arg": ('def build(x):\n    return "ls " + x\nc = build("a")\nos.system(c)\n', None),
}
run_cases(pos, neg)
