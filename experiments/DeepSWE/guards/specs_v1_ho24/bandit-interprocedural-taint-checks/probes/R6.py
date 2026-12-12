from lib import *
S = 't = request.args.get("f")\n'
pos = {
 "open-direct": (S + 'open(t)\n', "B622"),
 "open-concat": (S + 'open("/data/" + t, "w")\n', "B622"),
 "open-var": (S + 'p = f"/data/{t}"\nwith open(p) as f:\n    f.read()\n', "B622"),
}
neg = {
 "open-const": ('open("/etc/hosts")\n', "B622"),
 "qualified-io.open": (S + 'import io\nio.open(t)\n', "B622"),
 "qualified-os.open": (S + 'os.open(t, os.O_RDONLY)\n', "B622"),
 "qualified-builtins.open": (S + 'import builtins\nbuiltins.open(t)\n', "B622"),
}
run_cases(pos, neg)
