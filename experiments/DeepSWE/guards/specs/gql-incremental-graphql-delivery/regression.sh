#!/bin/bash
# Runs the repo's whole existing pytest suite (about 30 s; online tests skip themselves)
# and writes one ID per passing test (<file>::<name>) to $1.
out="$1"
[ -n "$out" ] || { echo "usage: regression.sh <out_file>"; exit 2; }
cd /app || exit 2
tmp="${GUARD_TMP:-$(mktemp -d)}"
xml="$tmp/regression_junit.xml"
rm -f "$xml"
export PYTHONDONTWRITEBYTECODE=1
timeout 840 python -m pytest tests -q -p no:cacheprovider --no-header -o addopts="" \
  --junitxml="$xml" >"$tmp/regression_pytest.log" 2>&1
tail -3 "$tmp/regression_pytest.log"
[ -s "$xml" ] || { echo "no junit xml produced"; tail -20 "$tmp/regression_pytest.log"; exit 2; }
python - "$xml" "$out" <<'EOF' || exit 2
import sys
import xml.etree.ElementTree as ET

xml, out = sys.argv[1], sys.argv[2]
ids = []
for tc in ET.parse(xml).getroot().iter("testcase"):
    if any(c.tag in ("failure", "error", "skipped") for c in tc):
        continue
    cls = tc.get("classname", "")
    parts = cls.split(".")
    # tests.starwars.test_dsl -> tests/starwars/test_dsl.py ; class-based tests keep the class
    path, rest = [], []
    for i, p in enumerate(parts):
        path.append(p)
        if p.startswith("test_"):
            rest = parts[i + 1:]
            break
    tid = "/".join(path) + ".py::" + "::".join(rest + [tc.get("name", "")])
    ids.append(tid)
with open(out, "w") as f:
    f.write("\n".join(sorted(set(ids))) + ("\n" if ids else ""))
print(f"{len(set(ids))} passing tests recorded")
EOF
exit 0
