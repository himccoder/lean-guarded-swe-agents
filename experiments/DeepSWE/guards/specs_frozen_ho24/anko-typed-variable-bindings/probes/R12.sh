. /guard/probes/lib.sh
for mode in typedopt plain; do
run $mode 'var x = 1' 'x = "s"' 'x = nil' 'x = 2.5' 'x' 'var a, b = 1, "z"' 'a = "q"' 'b = 3' 'a + "!"' 'y = 1' 'y = "s"' 'var k = [1, 2]' 'k = "s"'
ok 0; ok 1; ok 2; ok 3; ok 4 'float64|2.5'; ok 5; ok 6; ok 7; ok 8 'string|q!'; ok 9; ok 10; ok 11; ok 12
done
exit 0
