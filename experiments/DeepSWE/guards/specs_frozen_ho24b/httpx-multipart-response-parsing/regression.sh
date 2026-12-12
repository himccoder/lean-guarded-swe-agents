cd /app
out="$1"
export PYTHONDONTWRITEBYTECODE=1
junit="${GUARD_TMP:-/tmp}/reg_junit.xml"
python -m pytest -p no:cacheprovider -q --no-header \
  tests/models tests/test_exported_members.py tests/test_decoders.py tests/test_content.py \
  tests/test_multipart.py tests/test_exceptions.py tests/test_utils.py tests/test_wsgi.py tests/test_asgi.py tests/client \
  --junitxml="$junit" -o junit_family=xunit1 >"${GUARD_TMP:-/tmp}/reg.log" 2>&1
python - "$junit" "$out" <<'PY'
import sys, xml.etree.ElementTree as ET
try:
    root = ET.parse(sys.argv[1]).getroot()
except Exception as e:
    print("no junit output", e); sys.exit(2)
ids = []
for tc in root.iter("testcase"):
    if any(c.tag in ("failure", "error", "skipped") for c in tc):
        continue
    ids.append("%s::%s" % (tc.get("classname", "").replace(".", "/") , tc.get("name")))
open(sys.argv[2], "w").write("\n".join(sorted(ids)) + "\n")
PY
exit 0
