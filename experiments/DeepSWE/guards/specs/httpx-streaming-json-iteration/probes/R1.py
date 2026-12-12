from lib import *
need_api()
# accepted media types (case-insensitive, parameters allowed, application/*+json)
acc = ["application/json", "APPLICATION/JSON", "Application/Json; charset=utf-8",
       "application/json; foo=bar; charset=utf-8", "application/vnd.api+json", "application/ld+json",
       "application/problem+JSON; charset=UTF-8", "application/x-foo.bar+json"]
for ct in acc:
    expect_values(b'[1,2]', ct, [1, 2], label="accepted: ")
for ct in ["application/ndjson", "application/x-ndjson", "APPLICATION/X-NDJSON; charset=utf-8", "Application/NDJson"]:
    expect_values(b'1\n2\n', ct, [1, 2], label="accepted: ")
for ct in ["application/json-seq", "Application/JSON-SEQ", "application/json-seq; charset=utf-8"]:
    expect_values(b'\x1e1\n\x1e2\n', ct, [1, 2], label="accepted: ")
# rejected: DecodingError for every other (or missing) content type
rej = [None, "text/plain", "text/json", "image/svg+json", "text/x-foo+json", "application/xml",
       "application/jsonl", "application/octet-stream", "text/html; charset=utf-8", "application/x-www-form-urlencoded"]
for ct in rej:
    expect_error(b'[1,2]', ct, httpx.DecodingError, label="rejected: ")
finish()
