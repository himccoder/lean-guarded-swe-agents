"""Small parsing helpers for the scc bounded-memory probes (run with python3 -I).

  check.py stats ERRFILE            -> prints "<n_lines> <spills|-> <peak|->" for stderr lines starting "bounded-memory:"
  check.py sorted FILE KEY NROWS    -> exit 0 if the csv-stream text in FILE has NROWS data rows sorted by KEY, else 1
  check.py totals A B               -> exit 0 if the tabular/wide "Total" rows of A and B have equal numbers, else 1
  check.py middle U B               -> U/B are "json,tabular,csv" multi outputs; exit 0 if json and csv sections of B
                                       equal those of U and B has a Total row in between, else 1
"""
import csv
import io
import re
import sys

HEADER = "Language,Provider,Filename,Lines,Code,Comments,Blanks,Complexity,Bytes,Uloc"
NUMCOL = {"lines": 3, "code": 4, "comments": 5, "blanks": 6, "complexity": 7}


def stats(path):
    lines = [l for l in open(path, encoding="utf-8", errors="replace").read().splitlines()
             if l.startswith("bounded-memory:")]
    sp = pk = "-"
    if len(lines) == 1:
        m = re.search(r"(?<![A-Za-z0-9_])spills=(\d+)(?![\d.])", lines[0])
        n = re.search(r"(?<![A-Za-z0-9_])peak_in_memory_files=(\d+)(?![\d.])", lines[0])
        sp = m.group(1) if m else "-"
        pk = n.group(1) if n else "-"
    print(len(lines), sp, pk)
    return 0


def sorted_rows(path, key, nrows):
    text = open(path, encoding="utf-8", errors="replace").read()
    lines = text.splitlines()
    if not lines or lines[0] != HEADER:
        print(f"csv-stream output does not start with the header line {HEADER!r} (got {lines[:1]!r})")
        return 1
    rows = list(csv.reader(io.StringIO("\n".join(lines[1:]))))
    rows = [r for r in rows if r]
    if len(rows) != int(nrows) or any(len(r) != 10 for r in rows):
        print(f"expected {nrows} csv-stream data rows of 10 fields, got {len(rows)} rows")
        return 1
    if key in NUMCOL:
        c = NUMCOL[key]
        vals = [int(r[c]) for r in rows]
        for i in range(1, len(vals)):
            if vals[i] > vals[i - 1]:
                print(f"--sort {key}: rows not in descending {key} order: row {i} has {key}={vals[i - 1]} "
                      f"({rows[i - 1][2]}) but row {i + 1} has {vals[i]} ({rows[i][2]})")
                return 1
        return 0
    if key == "name":
        fn = [r[2] for r in rows]
        loc = [r[1] for r in rows]
        if fn == sorted(fn) or loc == sorted(loc):
            return 0
        bad = next(i for i in range(1, len(fn)) if fn[i] < fn[i - 1])
        print(f"--sort name: rows not in ascending name order: {fn[bad - 1]!r} is emitted before {fn[bad]!r}")
        return 1
    print(f"unknown key {key}")
    return 2


def total_row(path):
    for l in open(path, encoding="utf-8", errors="replace").read().splitlines():
        if l.startswith("Total "):
            return l, re.findall(r"-?\d+(?:\.\d+)?", l)
    return None, None


def totals(a, b):
    la, na = total_row(a)
    lb, nb = total_row(b)
    if la is None:
        print(f"no 'Total' row in unbounded output {a}")
        return 2
    if lb is None:
        print("bounded output has no 'Total' row")
        return 1
    ok = len(na) == len(nb)
    if ok:
        for x, y in zip(na, nb):
            if "." in x or "." in y:
                ok &= abs(float(x) - float(y)) <= 0.011
            else:
                ok &= x == y
    if not ok:
        print(f"Total row differs: unbounded {la.split()!r} vs bounded {lb.split()!r}")
        return 1
    return 0


def sections(path):
    lines = open(path, encoding="utf-8", errors="replace").read().split("\n")
    try:
        k = next(i for i, l in enumerate(lines) if l.startswith("Language,Lines,Code"))
    except StopIteration:
        return None
    return lines[0], lines[1:k], lines[k:]


def middle(u, b):
    su, sb = sections(u), sections(b)
    if su is None:
        print("unbounded output has no csv section")
        return 2
    if sb is None:
        print("bounded combined output has no csv summary section (expected json, then tabular, then csv)")
        return 1
    if su[0] != sb[0]:
        print("bounded combined output does not start with the same json section as the unbounded output")
        return 1
    if su[2] != sb[2]:
        print("bounded combined output does not end with the same csv section as the unbounded output")
        return 1
    tu = [l for l in su[1] if l.startswith("Total ")]
    tb = [l for l in sb[1] if l.startswith("Total ")]
    if tu != tb:
        print(f"tabular section between json and csv: Total row {tb!r} differs from unbounded {tu!r}")
        return 1
    return 0


if __name__ == "__main__":
    cmd, args = sys.argv[1], sys.argv[2:]
    fn = {"stats": stats, "sorted": sorted_rows, "totals": totals, "middle": middle}[cmd]
    sys.exit(fn(*args))
