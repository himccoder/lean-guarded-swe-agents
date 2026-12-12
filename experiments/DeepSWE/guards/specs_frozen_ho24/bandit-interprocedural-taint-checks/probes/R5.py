from lib import *
S = 't = request.args.get("c")\n'
pos = {
 "os.system": (S + 'os.system(t)\n', "B621"),
 "os.popen": (S + 'os.popen("ls " + t)\n', "B621"),
 "subprocess.call": (S + 'subprocess.call(t, shell=True)\n', "B621"),
 "subprocess.run": (S + 'subprocess.run(f"ls {t}", shell=True)\n', "B621"),
 "subprocess.Popen": (S + 'subprocess.Popen("ls " + t, shell=True)\n', "B621"),
}
neg = {
 "call-no-shell": (S + 'subprocess.call(["ls", t])\n', "B621"),
 "run-shell-false": (S + 'subprocess.run(t, shell=False)\n', "B621"),
 "Popen-no-shell": (S + 'subprocess.Popen(["ls", t])\n', "B621"),
 "shell-true-const": ('subprocess.run("ls -l", shell=True)\n', "B621"),
 "system-const": ('os.system("ls -l")\n', "B621"),
}
run_cases(pos, neg)
