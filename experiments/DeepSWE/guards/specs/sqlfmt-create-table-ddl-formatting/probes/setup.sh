#!/bin/bash
# Records whether the sqlfmt package imports (the "build" for a pure-python repo).
cd /app
if python -c "import sqlfmt.api, sqlfmt.mode, sqlfmt.query_formatter" 2>"$GUARD_SHARED/import_err"; then
  echo ok > "$GUARD_SHARED/import_status"
else
  echo fail > "$GUARD_SHARED/import_status"
fi
exit 0
