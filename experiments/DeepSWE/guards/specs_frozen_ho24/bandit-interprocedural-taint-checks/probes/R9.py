from lib import *
S = 't = request.args.get("q")\n'
pos = {
 "ctrl-sql": (S + 'sqlite3.connect(":memory:").execute("SELECT " + t)\n', "B620"),
 "ctrl-shell": (S + 'os.system("ls " + t)\n', "B621"),
 "ctrl-path": (S + 'open("/d/" + t)\n', "B622"),
 "ctrl-xss": (S + 'make_response("<p>" + t)\n', "B624"),
}
neg = {
 "int-sql": (S + 'sqlite3.connect(":memory:").execute("SELECT " + int(t))\n', "B620"),
 "int-var-sql": (S + 'n = int(t)\nsqlite3.connect(":memory:").execute(f"SELECT {n}")\n', "B620"),
 "shlex.quote": (S + 'os.system("ls " + shlex.quote(t))\n', "B621"),
 "shlex.quote-var": (S + 'q = shlex.quote(t)\nos.system(f"ls {q}")\n', "B621"),
 "basename": (S + 'open("/d/" + os.path.basename(t))\n', "B622"),
 "basename-var": (S + 'b = os.path.basename(t)\nopen(b)\n', "B622"),
 "flask.escape": (S + 'make_response("<p>" + flask.escape(t))\n', "B624"),
 "markupsafe.escape": (S + 'render_template_string("<p>" + markupsafe.escape(t))\n', "B624"),
 "markupsafe.escape-var": (S + 'e = markupsafe.escape(t)\nmake_response(f"<p>{e}</p>")\n', "B624"),
 "escape-imported": (S + 'from markupsafe import escape\nmake_response("<p>" + escape(t))\n', "B624"),
}
run_cases(pos, neg)
