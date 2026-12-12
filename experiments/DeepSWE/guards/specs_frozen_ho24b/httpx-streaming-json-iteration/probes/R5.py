from lib import *
need_api()
N = "application/x-ndjson"
V = lambda b, e, **k: expect_values(b, N, e, **k)
V(b'1\n2\n3\n', [1, 2, 3])
V(b'1\n2\n3', [1, 2, 3])
V(b'1\r2\r3\r', [1, 2, 3])
V(b'1\r\n2\r\n3', [1, 2, 3])
V(b'1\n2\r3\r\n4\n', [1, 2, 3, 4])
V(b'{"a":1}\n{"b":[2]}\n"s"\nnull\n', [{"a": 1}, {"b": [2]}, "s", None])
V(b'\n\n{"a":1}\n   \n\t\n\r\n{"b":2}\n\n', [{"a": 1}, {"b": 2}])
V(b'  {"a":1}  \n\t2\t\n', [{"a": 1}, 2])
V(b'', []); V(b'\n', []); V(b' \n\t\r\n  \n', [])
V(b'\xef\xbb\xbf{"a":1}\n{"b":2}\n', [{"a": 1}, {"b": 2}])
V(b'\n  \n\xef\xbb\xbf{"a":1}\n{"b":2}\n', [{"a": 1}, {"b": 2}])
V(b'\xef\xbb\xbf5', [5])
# only LF, CR, CRLF separate lines: other Unicode line boundaries inside a JSON string do not
V('{"a":"x y"}\n{"a":"p q"}\n"\u0085z"\n'.encode("utf-8"),
  [{"a": "x y"}, {"a": "p q"}, "\u0085z"])
V(b'1\n2\n{"a":"\xc3\xa9"}\r\n', [1, 2, {"a": "é"}], chunk=1)
# errors
E = lambda b: expect_error(b, N)
for bad in [b'1 2\n', b'{"a":1} {"b":2}\n', b'{"a":1}x\n', b'{"a":1}\n{bad}\n', b'1\n[2\n', b'{"a":\n1}\n', b'1\n2 3\n4\n',
            b'1\n\xef\xbb\xbf2\n',            # BOM on second non-blank line
            b'\xef\xbb\xbf1\n\xef\xbb\xbf2\n',
            b'1\n\n\xef\xbb\xbf2\n', b'{"a":1}\n}\n']:
    E(bad)
finish()
