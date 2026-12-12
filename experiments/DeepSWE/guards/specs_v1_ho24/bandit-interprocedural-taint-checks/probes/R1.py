from lib import *
src = {
 "request.args.get": 'v = request.args.get("q")',
 "request.args[]": 'v = request.args["q"]',
 "request.form.get": 'v = request.form.get("q")',
 "request.form[]": 'v = request.form["q"]',
 "request.cookies.get": 'v = request.cookies.get("q")',
 "request.cookies[]": 'v = request.cookies["q"]',
 "sys.argv[1]": 'v = sys.argv[1]',
 "input()": 'v = input()',
 "os.environ.get": 'v = os.environ.get("Q")',
 "os.environ[]": 'v = os.environ["Q"]',
}
pos = {k: (v + '\nos.system(v)\n', "B621") for k, v in src.items()}
neg = {
 "constant": ('v = "ls"\nos.system(v)\n', None),
 "other request attr": ('v = request.method\nos.system(v)\n', None),
}
run_cases(pos, neg)
