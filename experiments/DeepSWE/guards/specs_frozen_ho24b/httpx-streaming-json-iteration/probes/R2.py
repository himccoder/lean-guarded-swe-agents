from lib import *
need_api()
# invalid charset -> DecodingError (all three media types)
for ct in ["application/json", "application/ndjson", "application/json-seq"]:
    body = {"application/json": b'[1]', "application/ndjson": b'1\n', "application/json-seq": b'\x1e1\n'}[ct]
    for cs in ["no-such-codec", "bogus-9"]:
        expect_error(body, f"{ct}; charset={cs}", httpx.DecodingError, label="invalid charset: ")
# valid charsets decode the payload
expect_values('["café"]'.encode("latin-1"), "application/json; charset=latin-1", ["café"])
expect_values('["café"]'.encode("latin-1"), "application/json; charset=ISO-8859-1", ["café"])
expect_values('["é€"]'.encode("utf-16"), "application/json; charset=utf-16", ["é€"])
expect_values('{"a":"é"}\n{"b":2}\n'.encode("latin-1"), "application/x-ndjson; charset=latin-1", [{"a": "é"}, {"b": 2}])
expect_values('\x1e"é"\n'.encode("latin-1"), "application/json-seq; charset=latin-1", ["é"])
expect_values('["é€"]'.encode("utf-8"), "application/json; charset=utf-8", ["é€"])
finish()
