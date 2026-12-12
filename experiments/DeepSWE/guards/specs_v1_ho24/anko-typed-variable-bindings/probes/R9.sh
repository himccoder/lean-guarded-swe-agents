. /guard/probes/lib.sh
run typed 'var a: interface = 1; a = nil' 'var s: []int64 = make([]int64); s = nil' 'var m: map[string]int64 = make(map[string]int64); m = nil' 'var p: *int64 = new(int64); p = nil' 'var c: chan int64 = make(chan int64); c = nil' 'var s2: []int64; s2 = nil' 's = "x"' 's = make([]int64)' 'm = "x"' 'm = make(map[string]int64)'
for i in 0 1 2 3 4 5; do ok $i; done
err 6 'type error' s string; ok 7; err 8 'type error' m string; ok 9
exit 0
