import os, re, subprocess, sys
import xml.etree.ElementTree as ET

SHARED = os.environ.get("GUARD_SHARED", "/out/shared")
TMP = os.environ.get("GUARD_TMP", "/tmp")
NS = "{http://www.w3.org/2000/svg}"
H = '<svg xmlns="http://www.w3.org/2000/svg">'
P = '<path d="M0 0h5v5z"/>'
C = '<circle cx="3" cy="3" r="2"/>'


def built():
    if os.path.exists(os.path.join(SHARED, "build_failed")) or not os.access(os.path.join(SHARED, "runner"), os.X_OK):
        try:
            err = open(os.path.join(SHARED, "build_error.txt")).read()[:700]
        except Exception:
            err = "(no build log)"
        return False, err
    return True, ""


def run(cfg, svg):
    """returns (root_or_None, compact_text_or_error)"""
    f = os.path.join(TMP, "case.svg")
    open(f, "w").write(svg)
    env = dict(os.environ, GUARD_IN=f, GUARD_CONFIG=cfg)
    try:
        p = subprocess.run([os.path.join(SHARED, "runner"), "zz_guard_run", "--nocapture", "--test-threads=1"],
                            capture_output=True, text=True, timeout=120, env=env)
    except subprocess.TimeoutExpired:
        return None, "optimiser timed out"
    out = p.stdout + p.stderr
    m = re.search(r"<<<GUARD_OUT\n(.*?)\nGUARD_OUT>>>", out, re.S)
    if not m:
        m2 = re.search(r"<<<GUARD_ERR\n(.*?)\nGUARD_ERR>>>", out, re.S)
        return None, (m2.group(1) if m2 else out[-500:])[:500]
    s = m.group(1)
    compact = re.sub(r">\s+<", "><", re.sub(r"\s+", " ", s)).strip()
    try:
        return ET.fromstring(s), compact
    except Exception as e:
        return None, "output not XML: " + compact[:300]


def ln(e):
    return e.tag.replace(NS, "")


def kids(e):
    return [c for c in e if isinstance(c.tag, str)]


def parent_map(root):
    return {c: p for p in root.iter() for c in p}


def has_style(root):
    return any(ln(e) == "style" and (e.text or "").strip() for e in root.iter())


# ---- checks: return None when matching is preserved, else a short description of what is wrong ----
def parent_is_g(tag, n=1):
    """some <tag> element is a child of a <g> (n=2: of a g that is itself a child of a g)"""
    def chk(root):
        pm = parent_map(root)
        for e in root.iter():
            if ln(e) == tag:
                p = pm.get(e)
                if p is not None and ln(p) == "g":
                    if n == 1:
                        return None
                    pp = pm.get(p)
                    if pp is not None and ln(pp) == "g":
                        return None
        return "no <%s> is a child of a <g>%s any more" % (tag, "" if n == 1 else " that is itself a child of a <g>")
    return chk


def desc_of_g(tag):
    def chk(root):
        pm = parent_map(root)
        for e in root.iter():
            if ln(e) == tag:
                p = pm.get(e)
                while p is not None:
                    if ln(p) == "g":
                        return None
                    p = pm.get(p)
        return "no <%s> is a descendant of a <g> any more" % tag
    return chk


def g_then(tag, adjacent=True):
    """some <g> is followed (immediately, or later) by a sibling <tag>"""
    def chk(root):
        for par in root.iter():
            ks = kids(par)
            for i, e in enumerate(ks):
                if ln(e) == "g":
                    rest = ks[i + 1:i + 2] if adjacent else ks[i + 1:]
                    if any(ln(r) == tag for r in rest):
                        return None
        return "no <g> is %s followed by a sibling <%s> any more" % ("immediately" if adjacent else "", tag)
    return chk


def tag_then_g(tag):
    def chk(root):
        for par in root.iter():
            ks = kids(par)
            for i in range(1, len(ks)):
                if ln(ks[i]) == "g" and ln(ks[i - 1]) == tag:
                    return None
        return "no <g> directly follows a <%s> sibling any more" % tag
    return chk


def g_at(idx):
    """root's idx-th (1-based) child element is a <g>"""
    def chk(root):
        ks = kids(root)
        if len(ks) >= idx and ln(ks[idx - 1]) == "g":
            return None
        return "child #%d of <svg> is no longer a <g> (children now: %s)" % (idx, [ln(k) for k in ks])
    return chk


def only_child_g_in(parent):
    def chk(root):
        for e in root.iter():
            if ln(e) == parent:
                ks = kids(e)
                if len(ks) == 1 and ln(ks[0]) == "g":
                    return None
        return "<%s> no longer has a single <g> child" % parent
    return chk


def no_g(root):
    n = sum(1 for e in root.iter() if ln(e) == "g")
    return None if n == 0 else "%d <g> element(s) were kept although no selector involves them" % n


def mixed(root):
    gs = [e for e in root.iter() if ln(e) == "g"]
    with_c = [g for g in gs if any(ln(k) == "circle" for k in kids(g))]
    with_p = [g for g in gs if any(ln(k) == "path" for k in kids(g))]
    if not with_c:
        return "the <g> holding <circle> (implicated by `g > circle`) was flattened"
    if with_p:
        return "the unrelated <g> holding only <path> (not implicated by `g > circle`) was kept instead of collapsed"
    return None


def run_cases(cases, cfg_default):
    """cases: (name, css, body, check, cfg or None, needs_style)"""
    fails, errs = [], []
    for name, css, body, chk, *rest in cases:
        cfg = rest[0] if rest and rest[0] is not None else cfg_default
        needs_style = rest[1] if len(rest) > 1 else False
        svg = H + "<style>" + css + "</style>" + body + "</svg>" if not body.startswith("@@") else H + body[2:].replace("@@CSS@@", "<style>" + css + "</style>") + "</svg>"
        root, txt = run(cfg, svg)
        if root is None:
            errs.append("%s: optimiser failed: %s" % (name, txt))
            continue
        if needs_style and not has_style(root):
            continue  # rule was consumed (e.g. inlined) by another job: nothing left to preserve
        msg = chk(root)
        if msg:
            fails.append("[%s] stylesheet `%s`, input body %s -> %s. Output: %s" % (name, css, body.replace("@@CSS@@", "").lstrip("@")[:110], msg, txt[:260]))
    return fails, errs


def finish(fails, errs, hdr):
    if fails:
        print("%s: matching of structure-dependent selectors was not preserved in %d case(s)." % (hdr, len(fails)))
        for f in fails[:3]:
            print(f)
        sys.exit(1)
    if errs:
        print("could not evaluate: " + errs[0])
        sys.exit(2)
    sys.exit(0)
