. /guard/probes/lib.sh
# nil to a primitive-typed variable is an error; message names variable, '<nil>' and the reflected target type
t() { # name decl-type init expected-go-type
  run typed "var $1: $2 = $3" "$1 = nil" "$1"
  ok 0; err 1 'type error' "$1" '<nil>' "$4"; ok 2
}
t n int 5 int
t n64 int64 5 int64
t s string '"a"' string
t b bool true bool
t f float64 1.5 float64
t r rune gorune int32
t by byte gobyte uint8
exit 0
