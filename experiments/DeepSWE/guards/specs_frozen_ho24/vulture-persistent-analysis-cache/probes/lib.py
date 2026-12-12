import hashlib, json, os, pathlib, shutil, subprocess, sys

PROBES = pathlib.Path(__file__).resolve().parent
REPO = pathlib.Path("/app")


def fail(*lines):
    print("\n".join(str(l) for l in lines[:5]))
    sys.exit(1)


def skip(msg):
    print("probe could not evaluate: " + str(msg))
    sys.exit(2)


def tmp():
    return pathlib.Path(os.environ.get("GUARD_TMP", "/tmp/guard_tmp"))


def write(root, files):
    for rel, text in files.items():
        p = pathlib.Path(root) / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text)


def bump(path, text):
    p = pathlib.Path(path)
    p.write_text(text)
    st = p.stat()
    os.utime(p, (st.st_atime + 20, st.st_mtime + 20))


FLAT = {
    "a.py": "import b\n\ndef used_a():\n    return b.helper()\n\ndef dead_a():\n    pass\n\nused_a()\n",
    "b.py": "import c\n\ndef helper():\n    return c.base()\n\ndef dead_b():\n    pass\n",
    "c.py": "def base():\n    return 1\n\ndef dead_c():\n    pass\n",
    "d.py": "def dead_d():\n    pass\n",
}

PKG = {
    "pkg/__init__.py": "",
    "pkg/x.py": "from . import y\n\ndef use_x():\n    return y.fy()\n\nuse_x()\n",
    "pkg/y.py": "def fy():\n    return 1\n\ndef dead_y():\n    pass\n",
    "pkg/z.py": "from pkg.y import fy\n\ndef use_z():\n    return fy()\n\nuse_z()\n",
    "pkg/sub/__init__.py": "",
    "pkg/sub/w.py": "from ..y import fy\n\ndef use_w():\n    return fy()\n\nuse_w()\n",
    "other.py": "def dead_other():\n    pass\n",
}


def api(root, cache_dir, paths=None, settings=None, patch=None, exclude=None):
    """Scan via the Python API in a subprocess run from `root`. Returns (json, stderr)."""
    root = pathlib.Path(root)
    paths = [str(p) for p in (paths or [root])]
    args = {"cache_dir": str(cache_dir), "paths": paths, "settings": settings, "patch": patch,
            "exclude": exclude, "norm": [str(p) for p in root.rglob("*.py")]}
    r = subprocess.run([sys.executable, str(PROBES / "driver.py"), json.dumps(args)], cwd=str(root),
                       capture_output=True, text=True, timeout=240)
    for line in r.stdout.splitlines():
        if line.startswith("MISSING_IFACE"):
            fail(line[len("MISSING_IFACE "):])
    js = [l for l in r.stdout.splitlines() if l.startswith("JSON")]
    if not js:
        if "No module named 'vulture.cache'" in r.stderr:
            fail("module vulture.cache does not exist")
        if "Traceback" in r.stderr and ("cache" in r.stderr.lower()):
            fail("Python API scan with cache_dir crashed: " + r.stderr.strip().splitlines()[-1])
        skip("driver failed: " + r.stderr[-300:])
    return json.loads(js[0][4:]), r.stderr


def cli(root, args, cwd=None):
    r = subprocess.run([sys.executable, "-m", "vulture", *args], cwd=str(cwd or root),
                       capture_output=True, text=True, timeout=240)
    return r


def sha(path):
    return hashlib.sha256(pathlib.Path(path).read_bytes()).hexdigest()


def cache_files(cache_dir):
    return pathlib.Path(cache_dir) / "cache.json", pathlib.Path(cache_dir) / "cache.json.meta", pathlib.Path(cache_dir) / "cache.json.bak"


def need_ok(js, what):
    if js.get("nostats"):
        fail("Vulture._cache_stats is missing after scavenge() with cache_dir (%s)" % what)


def names(js):
    return sorted((pathlib.Path(i[0]).name, i[1]) for i in js["items"])


def sets(js, root, files):
    """Map file names to which of scanned/reused they are in (by normalized path)."""
    norm = js["norm"]
    rn = {pathlib.Path(p).relative_to(root).as_posix(): n for p, n in norm.items()}
    inv = {}
    for rel, n in rn.items():
        inv[n] = rel
    sc = {inv.get(p, p) for p in js["scanned"]}
    re_ = {inv.get(p, p) for p in js["reused"]}
    return sc, re_
