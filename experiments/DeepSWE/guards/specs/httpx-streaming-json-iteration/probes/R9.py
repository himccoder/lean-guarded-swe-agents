from lib import *
need_api()
RS = "\x1e"
cases = [
 ("application/json", ('﻿[{"k":"é€\U0001F600"}, "xé", 3]').encode("utf-8"), [{"k": "é€\U0001F600"}, "xé", 3]),
 ("application/json", ('[{"k":"é€\U0001F600"}, "x"]').encode("utf-16"), [{"k": "é€\U0001F600"}, "x"]),
 ("application/ndjson", '{"a":"é\U0001F600"}\r\n\r\n{"b":2}\r{"c":"€"}\n'.encode("utf-8"), [{"a": "é\U0001F600"}, {"b": 2}, {"c": "€"}]),
 ("application/ndjson", '{"a":"é"}\n\n2\n'.encode("utf-16-le"), [{"a": "é"}, 2]),
 ("application/json-seq", (RS + '{"a":"é\U0001F600"}\n' + RS + '2\n' + RS + '\n' + RS + '"€"').encode("utf-8"), [{"a": "é\U0001F600"}, 2, "€"]),
 ("application/json; charset=latin-1", '["éè"]'.encode("latin-1"), ["éè"]),
]
for ct, body, exp in cases:
    for n in (1, 2, 3, 5, 7):
        expect_values(body, ct, exp, variants=["sync-stream", "async-stream"], chunk=n, label=f"chunk={n}: ")
# an error that sits late in the payload is still an error with small chunks
expect_error(b'[1,2,3] 4', "application/json", variants=["sync-stream", "async-stream"], label="chunked: ")
finish()
