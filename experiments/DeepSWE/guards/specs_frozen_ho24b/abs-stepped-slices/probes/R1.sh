#!/bin/bash
# R1: AST stringification of stepped ranges (and unchanged stringification of existing forms)
source /guard/probes/lib.sh
need_build
cd /app || exit 2
F=/app/parser/zz_guard_R1_test.go
trap 'rm -f "$F"' EXIT
cat > "$F" <<'GO'
package parser

import (
	"testing"

	"github.com/abs-lang/abs/lexer"
)

func TestZZGuardR1(t *testing.T) {
	cases := [][2]string{
		{"myArray[99 : 101 : 2]", "(myArray[99:101:2])"},
		{"myArray[::2]", "(myArray[::2])"},
		{"myArray[4::-1]", "(myArray[4::(-1)])"},
		{"myArray[99 : 101]", "(myArray[99:101])"},
		{"myArray[99 : ]", "(myArray[99:])"},
		{"myArray[1 + 1]", "(myArray[(1 + 1)])"},
	}
	for _, c := range cases {
		p := New(lexer.New(c[0]))
		program := p.ParseProgram()
		if len(p.Errors()) != 0 {
			t.Errorf("GUARD: parsing %q gave parser errors: %v", c[0], p.Errors())
			continue
		}
		if got := program.String(); got != c[1] {
			t.Errorf("GUARD: %q stringifies to %q, expected %q", c[0], got, c[1])
		}
	}
	// omitted components must be accepted by the parser
	for _, in := range []string{"myArray[:5:2]", "myArray[1::2]", "myArray[1:5:2]", "myArray[:5:-1]", "myArray[::-1]", "myArray[1:5:2][::3]"} {
		p := New(lexer.New(in))
		p.ParseProgram()
		if len(p.Errors()) != 0 {
			t.Errorf("GUARD: parsing %q gave parser errors: %v", in, p.Errors())
		}
	}
}
GO
OUT="$(go test ./parser -run TestZZGuardR1 -count=1 2>&1)"
if echo "$OUT" | grep -q 'GUARD:'; then
  echo "$OUT" | grep 'GUARD:' | head -n 5 | sed 's/^ *[a-z_0-9]*\.go:[0-9]*: //'
  exit 1
fi
if echo "$OUT" | grep -q '^ok'; then exit 0; fi
echo "go test ./parser did not run: $(echo "$OUT" | head -n 3)"
exit 2
