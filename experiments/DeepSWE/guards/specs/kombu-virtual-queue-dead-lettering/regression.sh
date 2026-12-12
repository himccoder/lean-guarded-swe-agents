#!/bin/bash
# Existing unit tests for the virtual/memory transports, Queue/Exchange entities and the base transport.
cd /app || exit 2
out="$1"
J="${GUARD_TMP:-/tmp}/reg-junit.xml"
python -m pytest t/unit/transport/virtual t/unit/transport/test_memory.py t/unit/transport/test_base.py t/unit/test_entity.py t/unit/test_messaging.py t/unit/test_connection.py -p no:cacheprovider -q --no-header -o addopts="" --junitxml="$J" >/dev/null 2>&1 </dev/null
[ -s "$J" ] || exit 2
python - "$J" "$out" <<'PY'
import sys, xml.etree.ElementTree as ET
root = ET.parse(sys.argv[1]).getroot()
ids = []
for tc in root.iter('testcase'):
    if any(ch.tag in ('failure', 'error', 'skipped') for ch in tc):
        continue
    ids.append('%s::%s' % (tc.get('classname'), tc.get('name')))
open(sys.argv[2], 'w').write('\n'.join(sorted(ids)) + '\n')
PY
exit 0
