from lib import *
need_api()
# advisory: an array on an NDJSON line / in a json-seq record is ONE value (only application/json flattens a top-level array)
expect_values(b'[1,2]\n[3]\n', "application/ndjson", [[1, 2], [3]], label="ndjson array line: ")
expect_values(b'\x1e[1,2]\n\x1e[3]\n', "application/json-seq", [[1, 2], [3]], label="json-seq array record: ")
finish()
