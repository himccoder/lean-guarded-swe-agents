"""Shared helpers for the transactional-reload probes (black-box: runs the built prometheus binary)."""
import json, os, re, shutil, signal, socket, subprocess, sys, time, urllib.request, urllib.error

SHARED = os.environ.get("GUARD_SHARED", "/tmp/guard_shared")
TMP = os.environ.get("GUARD_TMP", "/tmp/guard_tmp")
BIN = os.path.join(SHARED, "prometheus")
FEATURE = "transactional-reload-config"
KEYS = ["last_reload_id", "last_reload_successful", "error_category", "error_message", "applied_reloaders",
        "rollback_attempted", "rollback_successful", "failed_reloader", "reloader_timings_ms"]
RFC3339 = re.compile(r"^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(\.\d+)?(Z|[+-]\d\d:\d\d)$")


_ALL = []


def cleanup():
    for p in _ALL:
        try:
            if p.proc and p.proc.poll() is None:
                p.proc.kill()
                p.proc.wait(10)
        except Exception:
            pass


def fail(*lines):  # requirement violated
    for l in lines[:5]:
        print(l)
    sys.stdout.flush()
    cleanup()
    os._exit(1)


def skip(*lines):  # could not build the scenario
    for l in lines[:5]:
        print("probe could not run: " + l if l is lines[0] else l)
    sys.stdout.flush()
    cleanup()
    os._exit(2)


def build_error():
    p = os.path.join(SHARED, "build.err")
    if os.path.exists(p):
        return open(p, errors="replace").read()[-600:]
    if not os.path.exists(BIN):
        return "no binary was built (setup.sh did not run?)"
    return None


def require_binary(r0=False):
    e = build_error()
    if e:
        if r0:
            fail("go build ./cmd/prometheus failed: " + e.strip().replace("\n", " | ")[-500:])
        skip("build failed: " + e.strip().replace("\n", " | ")[-300:])


_n = [0]


def freeport():
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    p = s.getsockname()[1]
    s.close()
    return p


def write_atomic(path, text):
    d = os.path.dirname(path)
    os.makedirs(d, exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w") as f:
        f.write(text)
    os.replace(tmp, path)


def config(interval=31, qlog=None, rules=None):
    t = "global:\n  scrape_interval: %ds\n" % interval
    if qlog:
        t += "  query_log_file: %s\n" % qlog
    if rules:
        t += "rule_files:\n" + "".join("  - %s\n" % r for r in rules)
    return t


BAD_RULES = "groups:\n- name: g\n  rules:\n  - alert: A\n    expr: this is ((( not promql\n"


class Prom:
    def __init__(self, name, features=(FEATURE,), extra=(), cfg=None, datadir=None):
        _n[0] += 1
        self.dir = os.path.join(TMP, "%s_%d" % (name, _n[0]))
        os.makedirs(self.dir, exist_ok=True)
        self.cfgpath = os.path.join(self.dir, "prometheus.yml")
        self.data = datadir or os.path.join(self.dir, "data")
        self.port = freeport()
        self.base = "http://127.0.0.1:%d" % self.port
        self.features = list(features)
        self.extra = list(extra)
        self.proc = None
        self.logn = 0
        _ALL.append(self)
        if cfg is not None:
            write_atomic(self.cfgpath, cfg)

    def start(self, timeout=240):
        """Returns None when ready, else a string describing the failure."""
        self.logn += 1
        self.logpath = os.path.join(self.dir, "prom%d.log" % self.logn)
        args = [BIN, "--config.file=" + self.cfgpath, "--storage.tsdb.path=" + self.data,
                "--web.listen-address=127.0.0.1:%d" % self.port, "--web.enable-lifecycle"]
        for f in self.features:
            args.append("--enable-feature=" + f)
        args += self.extra
        env = dict(os.environ, no_proxy="127.0.0.1,localhost", NO_PROXY="127.0.0.1,localhost")
        self.proc = subprocess.Popen(args, stdout=open(self.logpath, "w"), stderr=subprocess.STDOUT, env=env, cwd=self.dir)
        end = time.time() + timeout
        while time.time() < end:
            if self.proc.poll() is not None:
                return "prometheus exited with code %s at startup: %s" % (self.proc.returncode, self.logtail())
            try:
                with urllib.request.urlopen(self.base + "/-/ready", timeout=3) as r:
                    if r.status == 200:
                        return None
            except Exception:
                pass
            time.sleep(0.5)
        return "prometheus not ready after %ds: %s" % (timeout, self.logtail())

    def logtail(self):
        try:
            return open(self.logpath, errors="replace").read()[-300:].replace("\n", " | ")
        except Exception:
            return ""

    def stop(self):
        if self.proc and self.proc.poll() is None:
            self.proc.send_signal(signal.SIGTERM)
            try:
                self.proc.wait(60)
            except subprocess.TimeoutExpired:
                self.proc.kill()
                self.proc.wait()

    def http(self, path, method="GET"):
        req = urllib.request.Request(self.base + path, method=method, data=b"" if method != "GET" else None)
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                return r.status, r.read().decode(errors="replace")
        except urllib.error.HTTPError as e:
            return e.code, e.read().decode(errors="replace")

    def reload_http(self):
        return self.http("/-/reload", "POST")[0]

    def sighup(self):
        self.proc.send_signal(signal.SIGHUP)

    def raw_state(self):
        code, body = self.http("/api/v1/status/reload")
        if code != 200:
            return code, None, body
        try:
            j = json.loads(body)
        except Exception:
            return code, None, body
        d = j["data"] if isinstance(j, dict) and isinstance(j.get("data"), dict) else j
        return code, d, body

    def state(self):
        code, d, body = self.raw_state()
        if code != 200 or not isinstance(d, dict):
            skip("GET /api/v1/status/reload gave HTTP %s (body %.150s)" % (code, body))
        return d

    def features_api(self):
        code, body = self.http("/api/v1/features")
        if code != 200:
            skip("GET /api/v1/features gave HTTP %s" % code)
        return json.loads(body)["data"]

    def config_yaml(self):
        code, body = self.http("/api/v1/status/config")
        return json.loads(body)["data"]["yaml"]

    def interval_in_config(self):
        m = re.search(r"scrape_interval:\s*(\d+)s", self.config_yaml())
        return int(m.group(1)) if m else None

    def metric(self, name):
        _, body = self.http("/metrics")
        for l in body.splitlines():
            if l.startswith(name + " "):
                return float(l.split()[1])
        return None

    def attempt(self, how="http", wait=15):
        """Trigger one reload and wait until the recorded outcome has a new last_reload_id.
        Returns (http_code_or_None, state, changed)."""
        prev = self.state().get("last_reload_id")
        time.sleep(1.1)
        code = None
        if how == "http":
            code = self.reload_http()
        elif how == "sighup":
            self.sighup()
        return code, *self.wait_new(prev, wait)

    def wait_new(self, prev, wait=15):
        end = time.time() + wait
        st = self.state()
        while st.get("last_reload_id") == prev and time.time() < end:
            time.sleep(0.5)
            st = self.state()
        return st, st.get("last_reload_id") != prev

    def state_files(self):
        out = []
        for root, _, files in os.walk(self.data):
            for f in files:
                p = os.path.join(root, f)
                try:
                    if os.path.getsize(p) > 2_000_000:
                        continue
                    b = open(p, "rb").read()
                except Exception:
                    continue
                if b'last_reload_id' in b:
                    out.append(p)
        return out


def falsy_text(v):
    return v in ("", None)


def check_common(st, ctx):
    """Type checks shared by every outcome. Returns list of problems."""
    probs = []
    for k in KEYS:
        if k not in st:
            probs.append("missing key %s" % k)
    if probs:
        return probs
    if st["error_category"] not in ("none", "load_error", "apply_error", "rollback_error"):
        probs.append("error_category=%r not in none/load_error/apply_error/rollback_error" % st["error_category"])
    if not isinstance(st["last_reload_successful"], bool):
        probs.append("last_reload_successful is not a boolean")
    if st["applied_reloaders"] is not None and not isinstance(st["applied_reloaders"], list):
        probs.append("applied_reloaders is not a list")
    return probs


def expect(ctx, st, **want):
    bad = []
    for k, v in want.items():
        if st.get(k) != v:
            bad.append("%s=%r (expected %r)" % (k, st.get(k), v))
    if bad:
        fail("%s: outcome has " % ctx + "; ".join(bad))


def done():
    for p in _ALL:
        p.stop()
    sys.exit(0)


def start_or(p, on_fail="skip"):
    e = p.start()
    if e:
        (fail if on_fail == "fail" else skip)(e)
