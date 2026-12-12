from lib import *
S = 't = request.args.get("q")\n'
pos = {
 "concat": (S + 'os.system("ls " + t)\n', "B621"),
 "concat-var": (S + 'c = "ls " + t\nos.system(c)\n', "B621"),
 "fstring": (S + 'c = f"ls {t}"\nos.system(c)\n', "B621"),
 "percent": (S + 'c = "ls %s" % t\nos.system(c)\n', "B621"),
 "format": (S + 'c = "ls {}".format(t)\nos.system(c)\n', "B621"),
 "augassign": (S + 'c = "ls "\nc += t\nos.system(c)\n', "B621"),
 "walrus": (S + 'if (c := t):\n    os.system(c)\n', "B621"),
 "multihop": (S + 'a = t\nb = a\nc = b\nd = c + "x"\nos.system(d)\n', "B621"),
 "multihop-inline-source": ('a = request.form["q"]\nb = f"{a}"\nc = b\nos.system(c)\n', "B621"),
}
neg = {
 "untainted-concat": ('x = "a"\nc = "ls " + x\nos.system(c)\n', None),
 "reassigned-clean": (S + 't = "safe"\nos.system("ls " + t)\n', None),
 "untainted-fstring": ('x = 5\nos.system(f"ls {x}")\n', None),
}
run_cases(pos, neg)
