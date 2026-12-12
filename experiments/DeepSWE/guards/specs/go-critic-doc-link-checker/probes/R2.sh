#!/bin/bash
cd /app || exit 2
if grep -rqE 'type DocLinkVisitor interface' checkers/internal/astwalk; then exit 0; fi
echo "astwalk package (checkers/internal/astwalk) does not declare 'type DocLinkVisitor interface'"
exit 1
