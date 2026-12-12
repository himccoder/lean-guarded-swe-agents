// Guard harness for expr-try-catch-errors.
//
// Usage: exprcheck <cases.json>
//
// Every case is an expression string that is compiled and run through the
// pre-existing public API of github.com/expr-lang/expr, in two modes:
//
//	env:  expr.Compile(code, expr.Env(env)) + expr.Run(program, env)   (type-checked)
//	eval: expr.Compile(code)                + expr.Run(program, env)   (what expr.Eval does)
//
// The env offers a few Go helpers with observable side effects (named counters),
// so that laziness, retries and finally clauses can be observed.
//
// Exit: 0 all cases hold, 1 at least one case violated, 2 harness problem.
package main

import (
	"encoding/json"
	"errors"
	"fmt"
	"os"
	"strings"

	"github.com/expr-lang/expr"
	"github.com/expr-lang/expr/file"
)

type Case struct {
	Desc             string          `json:"desc"`
	Expr             string          `json:"expr"`
	Modes            []string        `json:"modes"`
	Want             json.RawMessage `json:"want"`
	WantError        bool            `json:"want_error"`
	WantRuntimeError bool            `json:"want_runtime_error"`
	ErrorContains    string          `json:"error_contains"`
	Counts           map[string]int  `json:"counts"`
}

type User struct {
	Name string
}

func (u *User) Greet() string { return "hi " + u.Name }

var counts map[string]int

func newEnv() map[string]any {
	return map[string]any{
		// bump(name) increments counter name and returns its new value.
		"bump": func(name string) int {
			counts[name]++
			return counts[name]
		},
		// flaky(name, okAt) increments counter name; returns an error until the
		// counter reaches okAt, then returns the counter value.
		"flaky": func(name string, okAt int) (int, error) {
			counts[name]++
			if counts[name] < okAt {
				return 0, fmt.Errorf("transient failure #%d", counts[name])
			}
			return counts[name], nil
		},
		// fail(msg) returns a plain Go error with the given message.
		"fail": func(msg string) (int, error) {
			return 0, errors.New(msg)
		},
		// goIndex(i) indexes a Go slice of length 3 (Go runtime bounds panic for i >= 3).
		"goIndex": func(i int) int {
			s := []int{1, 2, 3}
			return s[i]
		},
		// nilDeref() dereferences a nil *User (Go nil pointer panic).
		"nilDeref": func() string {
			var u *User
			return u.Name
		},
		"nilUser": (*User)(nil),
	}
}

func norm(v any) string {
	var sb strings.Builder
	enc := json.NewEncoder(&sb)
	enc.SetEscapeHTML(false)
	if err := enc.Encode(v); err != nil {
		return fmt.Sprintf("%#v", v)
	}
	return strings.TrimSpace(sb.String())
}

func errMsg(err error) string {
	var fe *file.Error
	if errors.As(err, &fe) && fe.Message != "" {
		return fe.Message
	}
	return err.Error()
}

func oneLine(s string) string {
	s = strings.ReplaceAll(s, "\n", " | ")
	if len(s) > 160 {
		s = s[:160] + "..."
	}
	return s
}

// runCase returns "" when the case holds in the given mode, else a description of the violation.
func runCase(c Case, mode string) (res string) {
	counts = map[string]int{}
	env := newEnv()
	defer func() {
		if r := recover(); r != nil {
			res = fmt.Sprintf("Go panic escaped expr: %v", r)
		}
	}()
	var opts []expr.Option
	if mode == "env" {
		opts = append(opts, expr.Env(env))
	}
	program, cerr := expr.Compile(c.Expr, opts...)
	var out any
	var rerr error
	if cerr == nil {
		out, rerr = expr.Run(program, env)
	}
	err := cerr
	if err == nil {
		err = rerr
	}
	var problems []string
	switch {
	case c.Want != nil:
		if cerr != nil {
			problems = append(problems, fmt.Sprintf("expected result %s; got compile error: %s", string(c.Want), oneLine(cerr.Error())))
		} else if rerr != nil {
			problems = append(problems, fmt.Sprintf("expected result %s; got runtime error: %s", string(c.Want), oneLine(errMsg(rerr))))
		} else {
			var w any
			if e := json.Unmarshal(c.Want, &w); e != nil {
				return "HARNESS: bad want"
			}
			if norm(w) != norm(out) {
				problems = append(problems, fmt.Sprintf("expected result %s; got %s (%T)", norm(w), norm(out), out))
			}
		}
	case c.WantRuntimeError:
		if cerr != nil {
			problems = append(problems, fmt.Sprintf("expected successful compile and a runtime error from expr.Run; got compile error: %s", oneLine(cerr.Error())))
		} else if rerr == nil {
			problems = append(problems, fmt.Sprintf("expected a runtime error from expr.Run; got result %s", norm(out)))
		} else if c.ErrorContains != "" && !strings.Contains(errMsg(rerr), c.ErrorContains) {
			problems = append(problems, fmt.Sprintf("expected runtime error containing %q; got: %s", c.ErrorContains, oneLine(errMsg(rerr))))
		}
	case c.WantError:
		if err == nil {
			problems = append(problems, fmt.Sprintf("expected an error (compile or run); got result %s", norm(out)))
		} else if c.ErrorContains != "" && !strings.Contains(errMsg(err), c.ErrorContains) {
			problems = append(problems, fmt.Sprintf("expected error containing %q; got: %s", c.ErrorContains, oneLine(errMsg(err))))
		}
	}
	if len(problems) == 0 && cerr == nil {
		for k, n := range c.Counts {
			if counts[k] != n {
				problems = append(problems, fmt.Sprintf("expected %s to be evaluated %d time(s); it ran %d time(s)", describeCounter(k), n, counts[k]))
			}
		}
	}
	return strings.Join(problems, "; ")
}

func describeCounter(k string) string {
	return fmt.Sprintf("the call(s) on counter %q", k)
}

func main() {
	if len(os.Args) != 2 {
		fmt.Println("HARNESS: usage: exprcheck <cases.json>")
		os.Exit(2)
	}
	data, err := os.ReadFile(os.Args[1])
	if err != nil {
		fmt.Println("HARNESS:", err)
		os.Exit(2)
	}
	var cases []Case
	if err := json.Unmarshal(data, &cases); err != nil {
		fmt.Println("HARNESS: bad cases file:", err)
		os.Exit(2)
	}
	failed, printed := 0, 0
	maxPrint := 5
	if v := os.Getenv("GUARD_MAX_PRINT"); v != "" {
		fmt.Sscan(v, &maxPrint)
	}
	for _, c := range cases {
		modes := c.Modes
		if len(modes) == 0 {
			modes = []string{"env", "eval"}
		}
		for _, m := range modes {
			if p := runCase(c, m); p != "" {
				if strings.HasPrefix(p, "HARNESS") {
					fmt.Println(p)
					os.Exit(2)
				}
				failed++
				if printed < maxPrint {
					prefix := ""
					if c.Desc != "" {
						prefix = c.Desc + ": "
					}
					fmt.Printf("%s`%s` [%s mode]: %s\n", prefix, c.Expr, m, p)
					printed++
				}
				break // one report per case is enough
			}
		}
	}
	if failed > 0 {
		if failed > printed {
			fmt.Printf("(%d more violated case(s) not shown)\n", failed-printed)
		}
		os.Exit(1)
	}
}
