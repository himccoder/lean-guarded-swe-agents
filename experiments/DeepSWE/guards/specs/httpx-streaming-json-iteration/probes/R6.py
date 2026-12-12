from lib import *
need_api()
S = "application/json-seq"
RS = b'\x1e'
V = lambda b, e, **k: expect_values(b, S, e, **k)
V(b'', []); V(b'  \n\t\r\n ', [])
V(RS + b'1\n' + RS + b'2\n', [1, 2])
V(RS + b'1' + RS + b'2', [1, 2])
V(RS + b'{"a":1}\n' + RS + b'"x"\n' + RS + b'null\n', [{"a": 1}, "x", None])
V(b' \n\t' + RS + b'1\n', [1])
V(RS + b'1\n\n', [1])                         # at most one LF stripped; remaining whitespace is surrounding whitespace
V(RS + b'  1  \n' + RS + b'\t2\t', [1, 2])
V(RS + b'1\n  ' + RS + b'2', [1, 2])
V(RS + b'{"a":\n1}\n', [{"a": 1}])            # LF inside a record does not end it
V(RS + b'"a\xc3\xa9"\r\n' + RS + b'2\r\n', ["aé", 2])
# empty / whitespace-only records between two RS markers are ignored
V(RS + RS + b'1\n', [1])
V(RS + b'\n' + RS + b'1\n', [1])
V(RS + b' \n' + RS + b'1\n', [1])
V(RS + b'  ' + RS + b'1', [1])
V(RS + b'1\n' + RS + RS + b'2\n' + RS + b'\n' + RS + b'3', [1, 2, 3])
V(RS + b'1\n' + RS + b'2\n', [1, 2], chunk=1)
E = lambda b: expect_error(b, S)
for bad in [b'1\n', b'1' + RS + b'2', b'x' + RS + b'1\n', b'  \n{}\n' + RS + b'1\n',
            RS, RS + b'\n', RS + b' \n', RS + b'  \t\n', RS + b'  ',
            RS + b'1\n' + RS, RS + b'1\n' + RS + b'\n', RS + b'1\n' + RS + b' \n', RS + RS, RS + b'\n' + RS + b'\n',
            RS + b'1 2\n', RS + b'{"a":1}x\n', RS + b'{"a":\n' + RS + b'2\n', RS + b'1\n' + RS + b'{bad}\n', RS + b'[1\n']:
    E(bad)
finish()
