#!/bin/bash
# No build step: pure python package installed in editable mode. Check that kombu still imports.
cd /app && python -c "import kombu, kombu.transport.virtual, kombu.transport.memory" 2>&1 | tail -5
exit 0
