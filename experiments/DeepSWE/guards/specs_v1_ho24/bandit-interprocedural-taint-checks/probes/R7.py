from lib import *
S = 'u = request.args.get("u")\n'
pos = {
 "requests.get": (S + 'requests.get(u)\n', "B623"),
 "requests.post": (S + 'requests.post("http://" + u, data={})\n', "B623"),
 "urlopen": (S + 'urllib.request.urlopen(u)\n', "B623"),
 "requests.get-var": (S + 'x = f"http://{u}/a"\nrequests.get(x)\n', "B623"),
}
neg = {
 "const-url": ('requests.get("http://example.com")\n', "B623"),
}
run_cases(pos, neg)
