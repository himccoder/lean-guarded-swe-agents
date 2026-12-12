#!/bin/bash
cd /app
miss=""
for c in enable-safe-import disable-safe-import add-import-invariant remove-import-invariant list-import-invariants validate-import-invariants; do
  grep -q "sqlite-utils $c" docs/cli.rst || miss="$miss $c"
done
grep -q -- "--safe-mode" docs/cli.rst || miss="$miss --safe-mode"
if [ -n "$miss" ]; then
  echo "docs/cli.rst does not document:$miss (each new command needs an example line 'sqlite-utils <command> ...', and --safe-mode must be described)"
  exit 1
fi
exit 0
