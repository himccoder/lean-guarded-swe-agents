import sys
sys.path.insert(0, "/guard/probes")
from lib import *

import subprocess
r = subprocess.run([sys.executable, "-c", "import bandit.core.extension_loader, bandit.core.issue"],
    cwd=REPO, env=env(), capture_output=True, text=True)
if r.returncode != 0:
    print("bandit fails to import/load plugins: " + r.stderr.strip()[-400:])
    sys.exit(1)
have = loaded_ids()
missing = [i for i in NEW_IDS if i not in have]
if missing:
    print("bandit plugins %s are not registered (entry points in setup.cfg, "
          "@test_id)" % ", ".join(missing))
    sys.exit(1)
code = SQL + "q = request.args.get('q')\ncursor.execute('SELECT * FROM t WHERE a=' + q)\n"
res = scan({"simple": code})
if not hit(res, "simple", "B620"):
    print("simple example: user input from request.args.get('q') concatenated "
          "into cursor.execute(...) was not flagged by B620")
    sys.exit(1)
sys.exit(0)
