"""Helper run in a subprocess: scan paths through the Python API, print JSON stats."""
import json, sys, os
args = json.loads(sys.argv[1])
from vulture.core import Vulture
patch = args.get("patch")
if patch == "cache_version":
    import vulture.cache as c
    c.__version__ = str(c.__version__) + "+guard"
elif patch == "sys_version":
    sys.version = sys.version + " guard"
elif patch == "importlib_version":
    import importlib.metadata
    import vulture.cache  # noqa
    orig = importlib.metadata.version
    importlib.metadata.version = lambda n, *a, **k: str(orig(n, *a, **k)) + "+guard"
elif patch and patch.startswith("interrupt:"):
    target = patch.split(":", 1)[1]
    orig_scan = Vulture.scan
    def scan(self, code, filename=""):
        if os.path.basename(str(filename)) == target:
            raise KeyboardInterrupt
        return orig_scan(self, code, filename)
    Vulture.scan = scan
kw = {"cache_dir": args["cache_dir"]}
if args.get("settings") is not None:
    kw["cache_settings"] = args["settings"]
try:
    v = Vulture(**kw)
except TypeError as e:
    print("MISSING_IFACE Vulture() rejected cache_dir/cache_settings: %s" % e)
    sys.exit(0)
interrupted = False
try:
    v.scavenge(args["paths"], exclude=args.get("exclude"))
except KeyboardInterrupt:
    interrupted = True
import vulture.cache as c
def norm(p):
    try:
        return str(c.normalize_path(p))
    except Exception:
        return str(c.normalize_path(str(p)))
out = {"interrupted": interrupted, "norm": {p: norm(__import__("pathlib").Path(p)) for p in args.get("norm", [])}}
st = getattr(v, "_cache_stats", None)
if st is None:
    out["nostats"] = True
else:
    out["scanned"] = sorted(str(x) for x in st["scanned"])
    out["reused"] = sorted(str(x) for x in st["reused"])
    out["stat_types"] = [type(st["scanned"]).__name__, type(st["reused"]).__name__]
if not interrupted:
    out["items"] = [[str(i.filename), i.name, i.first_lineno, i.typ] for i in v.get_unused_code()]
print("JSON" + json.dumps(out))
