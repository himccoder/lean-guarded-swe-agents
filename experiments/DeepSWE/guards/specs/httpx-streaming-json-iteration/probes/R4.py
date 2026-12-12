from lib import *
need_api()
J = "application/json"
V = lambda b, e, **k: expect_values(b, J, e, **k)
V(b'[1,2,3]', [1, 2, 3])
V(b'[]', [])
V(b'[[1,2],{"a":[3]},"x",null,true]', [[1, 2], {"a": [3]}, "x", None, True])
V(b'{"a":1,"b":[2]}', [{"a": 1, "b": [2]}])
V(b'42', [42]); V(b'"str"', ["str"]); V(b'null', [None]); V(b'true', [True]); V(b'3.5', [3.5])
V(b' \n\t\r [1, 2] \n\t\r ', [1, 2])
V(b'\n\n{"a": 1}\n', [{"a": 1}])
V(b'\xef\xbb\xbf[1,2]', [1, 2])
V(b'\xef\xbb\xbf{"a":1}\n', [{"a": 1}])
V(b'\xef\xbb\xbf7', [7])
V(b'[1,2]', [1, 2], chunk=1)
V(b'[1,2]', [1, 2], chunk=2)
# errors
E = lambda b: expect_error(b, J)
for bad in [b'', b'   ', b'\n\t \r\n', b'[1,2] x', b'[1,2][3]', b'[1] [2]', b'1 2', b'{} {}', b'{"a":1}}', b'[1,2]]',
            b'[1,2] ,', b'"a" "b"', b'null null', b'[1,', b'[1,]', b'{"a":', b'{bad}', b'[1 2]', b'tru']:
    E(bad)
finish()
