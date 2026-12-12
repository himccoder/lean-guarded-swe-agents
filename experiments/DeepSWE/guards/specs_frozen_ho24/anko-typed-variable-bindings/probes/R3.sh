. /guard/probes/lib.sh
run typed 'var x: int64 = 10' 'x = "hello"' 'x' 'x = 20' 'x' 'x = 1.5' 'x'
ok 0; err 1 'type error' x string int64; ok 2 'int64|10'; ok 3; ok 4 'int64|20'; err 5 'type error' x float64 int64; ok 6 'int64|20'
run typed 'var y: int64 = "s"' 'var a, b: int64 = 1, "s"' 'var c: string = 1.5'
err 0 'type error' y string int64; err 1 'type error' b string int64; err 2 'type error' c float64 string
# value taken from another variable
run typed 'var p: int64 = 1' 'var q: string = "s"' 'q = p' 'u = "str"' 'p = u' 'p = p + 1' 'p'
ok 0; ok 1; err 2 'type error' q int64 string; ok 3; err 4 'type error' p string int64; ok 5; ok 6 'int64|2'
exit 0
