package main

import (
	"fmt"
	"os"
	"strings"

	"github.com/d5/tengo/v2"
	"github.com/d5/tengo/v2/stdlib"
)

func fail(f string, a ...interface{}) { fmt.Printf(f+"\n", a...); os.Exit(1) }
func skip(f string, a ...interface{}) {
	fmt.Printf("probe could not build its scenario: "+f+"\n", a...)
	os.Exit(2)
}

func I(n int64) tengo.Object { return &tengo.Int{Value: n} }

func show(o tengo.Object) string {
	if o == nil {
		return "<nil>"
	}
	return fmt.Sprintf("%s(%s)", o.TypeName(), o.String())
}

func build(src string, mods tengo.ModuleGetter, adds map[string]interface{}) *tengo.Compiled {
	s := tengo.NewScript([]byte(src))
	if mods != nil {
		s.SetImports(mods)
	}
	for k, v := range adds {
		if err := s.Add(k, v); err != nil {
			skip("Script.Add(%s): %v", k, err)
		}
	}
	c, err := s.Compile()
	if err != nil {
		skip("script compile failed: %v", err)
	}
	return c
}

func run(src string, mods tengo.ModuleGetter, adds map[string]interface{}) *tengo.Compiled {
	c := build(src, mods, adds)
	if err := c.Run(); err != nil {
		skip("script run failed: %v", err)
	}
	return c
}

func get(c *tengo.Compiled, name string) tengo.Object {
	o := c.Get(name).Object()
	if o == nil || o == tengo.UndefinedValue {
		skip("global %q is undefined", name)
	}
	return o
}

// idx navigates map keys (string) and array indexes (int).
func idx(o tengo.Object, path ...interface{}) tengo.Object {
	for _, p := range path {
		switch k := p.(type) {
		case string:
			switch m := o.(type) {
			case *tengo.Map:
				o = m.Value[k]
			case *tengo.ImmutableMap:
				o = m.Value[k]
			default:
				skip("cannot index %s with %q", show(o), k)
			}
		case int:
			switch a := o.(type) {
			case *tengo.Array:
				o = a.Value[k]
			case *tengo.ImmutableArray:
				o = a.Value[k]
			default:
				skip("cannot index %s with %d", show(o), k)
			}
		}
		if o == nil {
			skip("path element %v missing", p)
		}
	}
	return o
}

func call(what string, fn tengo.Object, args ...tengo.Object) tengo.Object {
	if fn == nil || !fn.CanCall() {
		fail("%s: value %s does not report CanCall()", what, show(fn))
	}
	res, err := fn.Call(args...)
	if err != nil {
		fail("%s: Call returned error: %v", what, err)
	}
	if res == nil {
		fail("%s: Call returned a nil Object instead of the function's return value", what)
	}
	return res
}

func wantInt(what string, fn tengo.Object, want int64, args ...tengo.Object) {
	res := call(what, fn, args...)
	if i, ok := res.(*tengo.Int); !ok || i.Value != want {
		fail("%s: expected int %d, got %s", what, want, show(res))
	}
}

func wantGlobalInt(what string, c *tengo.Compiled, name string, want int64) {
	o := c.Get(name).Object()
	if i, ok := o.(*tengo.Int); !ok || i.Value != want {
		fail("%s: expected global %q == %d, got %s", what, name, want, show(o))
	}
}

func main() {
	if len(os.Args) < 2 {
		skip("no case")
	}
	switch os.Args[1] {
	case "r0":
		c := run(`add := func(a, b) { return a + b }`, nil, nil)
		add := get(c, "add")
		wantInt("add.Call(40, 2) on a function read from Compiled.Get after Run", add, 42, I(40), I(2))
	case "r1":
		c := run(`
n := 0
bump := func(by) { n += by; return n }
total := func() { return n }
r := bump(1)`, nil, nil)
		bump, total := get(c, "bump"), get(c, "total")
		wantInt("bump(10) after script ran bump(1)", bump, 11, I(10))
		wantInt("total() after Go bump", total, 11)
		wantGlobalInt("after Go call bump(10)", c, "n", 11)
		if err := c.Set("n", 100); err != nil {
			skip("Set: %v", err)
		}
		wantInt("bump(1) after Compiled.Set(\"n\", 100)", bump, 101, I(1))
	case "r2":
		// stdlib import used inside a function
		c := run(`math := import("math")
abs := func(x) { return math.abs(x) }`, stdlib.GetModuleMap("math"), nil)
		res := call("abs(-7) via imported stdlib math", get(c, "abs"), I(-7))
		if f, ok := res.(*tengo.Float); !ok || f.Value != 7 {
			fail("abs(-7) using import(\"math\") inside the function: expected float 7, got %s", show(res))
		}
		// source module exports
		mods := stdlib.GetModuleMap("math")
		mods.AddSourceModule("counter", []byte(`math := import("math")
n := 0
export {
  inc: func() { n += 1; return n },
  absf: func(x) { return math.abs(x) },
  add: func(a, b) { return a + b }
}`))
		src := `m := import("counter")
inc := m.inc
r := inc()`
		c = run(src, mods, nil)
		wantInt("module export inc() (script already called it once), via global alias", get(c, "inc"), 2)
		wantInt("module export m.inc() via the exported map, second Go call", idx(get(c, "m"), "inc"), 3)
		res = call("m.absf(-3) (module function using the module's own import)", idx(get(c, "m"), "absf"), I(-3))
		if f, ok := res.(*tengo.Float); !ok || f.Value != 3 {
			fail("m.absf(-3): expected float 3, got %s", show(res))
		}
		wantInt("m.add(2, 3)", idx(get(c, "m"), "add"), 5, I(2), I(3))
	case "r3":
		c := run(`
mk := func() { n := 0; return func() { n += 1; return n } }
c1 := mk()
c2 := mk()
r := c1()
adder := func(a) { return func(b) { return func(c) { return a + b + c } } }
add12 := adder(1)(2)`, nil, nil)
		wantInt("c1() from Go after the script called it once", get(c, "c1"), 2)
		wantInt("c1() second Go call", get(c, "c1"), 3)
		wantInt("c2() from Go (separate closure from the same factory)", get(c, "c2"), 1)
		wantInt("add12(3) with captures a=1,b=2", get(c, "add12"), 6, I(3))
		wantGlobalInt("script-visible value", c, "r", 1)
	case "r4":
		c := run(`
v := func(a, ...rest) { return [a, len(rest), rest] }
w := func(...xs) { return len(xs) }`, nil, nil)
		wantInt("w() with no arguments", get(c, "w"), 0)
		wantInt("w(1,2,3,4)", get(c, "w"), 4, I(1), I(2), I(3), I(4))
		res := call("v(7)", get(c, "v"), I(7))
		a, ok := res.(*tengo.Array)
		if !ok || len(a.Value) != 3 {
			fail("v(7): expected [7, 0, []], got %s", show(res))
		}
		if i, ok := a.Value[1].(*tengo.Int); !ok || i.Value != 0 {
			fail("v(7): variadic part should be empty, got len %s", show(a.Value[1]))
		}
		if r, ok := a.Value[2].(*tengo.Array); !ok || len(r.Value) != 0 {
			fail("v(7): variadic parameter should be an empty array, got %s", show(a.Value[2]))
		}
		res = call("v(7, 8, 9)", get(c, "v"), I(7), I(8), I(9))
		a, ok = res.(*tengo.Array)
		if !ok || len(a.Value) != 3 {
			fail("v(7,8,9): expected [7, 2, [8, 9]], got %s", show(res))
		}
		if i, ok := a.Value[1].(*tengo.Int); !ok || i.Value != 2 {
			fail("v(7,8,9): expected 2 variadic values, got %s", show(a.Value[1]))
		}
		if r, ok := a.Value[2].(*tengo.Array); !ok || len(r.Value) != 2 {
			fail("v(7,8,9): variadic parameter should be a 2-element array, got %s", show(a.Value[2]))
		}
	case "r5":
		base := `
plus := func(a, b) { return a + b }
arity := func(a, b) { return a }
va := func(a, ...r) { return a }
ef := func() { return error("boom") }
`
		c := run(base, nil, nil)
		ref := func(extra string) string {
			err := build(base+extra, nil, nil).Run()
			if err == nil {
				skip("in-script reference call %q did not fail", extra)
			}
			return err.Error()
		}
		first := func(s string) string { return strings.SplitN(s, "\n", 2)[0] }
		check := func(what, fname, extra string, needPos bool, args ...tengo.Object) {
			want := ref(extra)
			fn := get(c, fname)
			if !fn.CanCall() {
				fail("%s: %s does not report CanCall()", what, fname)
			}
			_, err := fn.Call(args...)
			if err == nil {
				fail("%s: expected an error like the in-script call (%q), Call returned no error", what, first(want))
			}
			if first(err.Error()) != first(want) {
				fail("%s: error text differs from the in-script call.\nin-script: %q\nGo call:   %q", what, first(want), first(err.Error()))
			}
			if needPos && !strings.Contains(err.Error(), "\n\tat (main):") {
				fail("%s: error lacks the source position line ('\\tat (main):L:C') that an in-script runtime error has: %q", what, err.Error())
			}
		}
		check("plus(1, \"x\") (invalid operation inside the body)", "plus", "r := plus(1, \"x\")", true, I(1), &tengo.String{Value: "x"})
		check("arity(1) on a 2-parameter function", "arity", "r := arity(1)", false, I(1))
		check("va() on a function needing at least 1 argument", "va", "r := va()", false)
		res := call("ef() returning an error value", get(c, "ef"))
		if e, ok := res.(*tengo.Error); !ok || e.Value == nil || e.Value.String() != `"boom"` && e.Value.String() != "boom" {
			fail("ef(): an error *value* returned by the function should be returned as an Error object, got %s", show(res))
		}
	case "r6":
		c := run(`
fib := func(n) { if n < 2 { return n }; return fib(n-1) + fib(n-2) }
mkfib := func() { f := func(n) { if n < 2 { return n }; return f(n-1) + f(n-2) }; return f }
lf := mkfib()
sum := func(n, acc) { if n == 0 { return acc }; return sum(n-1, acc+n) }
r := fib(5)`, nil, nil)
		wantInt("global recursive fib(15)", get(c, "fib"), 610, I(15))
		wantInt("recursive closure lf(15) (self reference through a captured variable)", get(c, "lf"), 610, I(15))
		wantInt("tail-recursive sum(5000, 0) (same depth that works in-script)", get(c, "sum"), 12502500, I(5000), I(0))
	case "r7":
		c := run(`
make := func() {
  n := 0
  return {
    inc: func() { n += 1; return n },
    list: [func() { return "a" }, func(x) { return x * 2 }],
    nested: {get: func() { return n }}
  }
}
mk2 := func() { n := 10; return func() { n += 1; return func() { return n } } }`, nil, nil)
		m := call("make()", get(c, "make"))
		wantInt("returned map: inc() first call", idx(m, "inc"), 1)
		wantInt("returned map: inc() second call", idx(m, "inc"), 2)
		wantInt("returned map: nested.get() sees the shared capture", idx(m, "nested", "get"), 2)
		wantInt("returned map: list[1](21)", idx(m, "list", 1), 42, I(21))
		res := call("returned map: list[0]()", idx(m, "list", 0))
		if s, ok := res.(*tengo.String); !ok || s.Value != "a" {
			fail("list[0](): expected \"a\", got %s", show(res))
		}
		f := call("mk2()", get(c, "mk2"))
		g := call("mk2()() returns a closure", f)
		wantInt("closure returned by a closure returned from Go call", g, 11)
	case "r8":
		var stored tengo.Object
		apply := &tengo.UserFunction{Name: "apply", Value: func(args ...tengo.Object) (tengo.Object, error) {
			if len(args) < 1 || !args[0].CanCall() {
				return nil, fmt.Errorf("apply: first argument is not callable")
			}
			res, err := args[0].Call(args[1:]...)
			if err != nil {
				return nil, err
			}
			if res == nil {
				return nil, fmt.Errorf("apply: callback Call returned nil")
			}
			return res, nil
		}}
		store := &tengo.UserFunction{Name: "store", Value: func(args ...tengo.Object) (tengo.Object, error) {
			stored = args[0]
			return nil, nil
		}}
		src := `
base := 10
mkc := func() { k := 100; return func(x) { k += x; return k } }
out := apply(func(x) { base += x; return base }, 5)
out2 := apply(mkc(), 1)
store(func(x) { base += x; return base })`
		s := tengo.NewScript([]byte(src))
		s.Add("apply", apply)
		s.Add("store", store)
		c, err := s.Compile()
		if err != nil {
			skip("compile: %v", err)
		}
		if err := c.Run(); err != nil {
			fail("script run failed when a Go callback calls a script function passed to it: %v", err)
		}
		wantGlobalInt("Go callback calling a script function that updates a global", c, "out", 15)
		wantGlobalInt("Go callback calling a closure", c, "out2", 101)
		wantGlobalInt("callback side effect on global base", c, "base", 15)
		if stored == nil {
			skip("store callback did not run")
		}
		wantInt("stored callback called from Go after Run", stored, 16, I(1))
		wantGlobalInt("global modified by the stored callback", c, "base", 16)
	case "r9":
		c := run(cloneScript, nil, nil)
		c2 := c.Clone()
		// plain global function
		wantInt("clone: bump() #1", get(c2, "bump"), 2)
		wantInt("clone: bump() #2", get(c2, "bump"), 3)
		wantGlobalInt("source global n after the clone's bump calls", c, "n", 1)
		wantGlobalInt("clone global n", c2, "n", 3)
		wantInt("source: bump() must continue from its own state (not affected by the clone)", get(c, "bump"), 2)
		wantGlobalInt("clone global n after source bump", c2, "n", 3)
		if err := c2.Set("n", 50); err != nil {
			skip("Set: %v", err)
		}
		wantGlobalInt("source n after Set on the clone", c, "n", 2)
		// captured local
		wantInt("clone: cnt() #1 (captured k was 1 at clone time)", get(c2, "cnt"), 2)
		wantInt("clone: cnt() #2", get(c2, "cnt"), 3)
		wantInt("source: cnt() unaffected by the clone's calls", get(c, "cnt"), 2)
		// nested callables
		paths := [][]interface{}{{"arr", 0}, {"arr", 1, "m"}, {"arr", 1, "deep", 0}}
		for _, p := range paths {
			wantInt(fmt.Sprintf("clone: %v() #1", p), idx(get(c2, p[0].(string)), p[1:]...), 1)
			wantInt(fmt.Sprintf("clone: %v() #2", p), idx(get(c2, p[0].(string)), p[1:]...), 2)
		}
		for _, p := range paths {
			wantInt(fmt.Sprintf("source: %v() unaffected by the clone's calls", p), idx(get(c, p[0].(string)), p[1:]...), 1)
		}
		// source module state through clone
		mods := func() tengo.ModuleGetter {
			m := tengo.NewModuleMap()
			m.AddSourceModule("counter", []byte(`n := 0
export {inc: func() { n += 1; return n }}`))
			return m
		}()
		mc := run(`m := import("counter")
r := m.inc()`, mods, nil)
		mc2 := mc.Clone()
		wantInt("clone: module export inc() #1", idx(get(mc2, "m"), "inc"), 2)
		wantInt("clone: module export inc() #2", idx(get(mc2, "m"), "inc"), 3)
		wantInt("source: module export inc() unaffected by the clone", idx(get(mc, "m"), "inc"), 2)
	case "r10":
		c1 := run(cloneScript, nil, nil)
		c2 := run(cloneScript, nil, nil)
		// captured locals: advance c1's counter to 3, transfer, then diverge
		wantInt("source cnt() #2", get(c1, "cnt"), 2)
		wantInt("source cnt() #3", get(c1, "cnt"), 3)
		if err := c2.Set("cnt", get(c1, "cnt")); err != nil {
			skip("Set: %v", err)
		}
		dst := get(c2, "cnt")
		wantInt("destination cnt() sees the captured value as of transfer time (3) and goes to 4", dst, 4)
		wantInt("destination cnt() #2", dst, 5)
		wantInt("source cnt() unaffected by destination calls (was 3 at transfer)", get(c1, "cnt"), 4)
		wantInt("source cnt() again", get(c1, "cnt"), 5)
		wantInt("destination cnt() unaffected by source calls made after the transfer", dst, 6)
		// the destination script's own code resolves the transferred function through its own globals
		wantInt("c2's script function useit() calls the transferred global cnt", get(c2, "useit"), 7)
		// globals resolve against the destination
		if err := c2.Set("bump", get(c1, "bump")); err != nil {
			skip("Set: %v", err)
		}
		if err := c2.Set("n", 100); err != nil {
			skip("Set: %v", err)
		}
		wantInt("transferred bump() must use the destination's global n (100)", get(c2, "bump"), 101)
		wantGlobalInt("destination global n after transferred bump()", c2, "n", 101)
		wantGlobalInt("source global n must not change by calling the transferred function", c1, "n", 1)
		wantInt("source bump() unaffected by the destination", get(c1, "bump"), 2)
		wantGlobalInt("destination global n unaffected by source bump()", c2, "n", 101)
	case "r11":
		forms := []struct {
			name string
			mk   func(f tengo.Object) interface{}
			path []interface{}
		}{
			{"[]interface{} holding the function", func(f tengo.Object) interface{} { return []interface{}{I(0), f} }, []interface{}{1}},
			{"map[string]interface{} holding the function", func(f tengo.Object) interface{} { return map[string]interface{}{"f": f} }, []interface{}{"f"}},
			{"*tengo.Array holding the function", func(f tengo.Object) interface{} { return &tengo.Array{Value: []tengo.Object{f}} }, []interface{}{0}},
			{"*tengo.Map holding the function", func(f tengo.Object) interface{} { return &tengo.Map{Value: map[string]tengo.Object{"f": f}} }, []interface{}{"f"}},
			{"*tengo.ImmutableMap holding the function", func(f tengo.Object) interface{} { return &tengo.ImmutableMap{Value: map[string]tengo.Object{"f": f}} }, []interface{}{"f"}},
			{"array in map in array", func(f tengo.Object) interface{} {
				return &tengo.Array{Value: []tengo.Object{&tengo.Map{Value: map[string]tengo.Object{"a": &tengo.ImmutableArray{Value: []tengo.Object{I(1), f}}}}}}
			}, []interface{}{0, "a", 1}},
		}
		for _, fm := range forms {
			c1 := run(cloneScript, nil, nil)
			c2 := run(cloneScript, nil, nil)
			f := get(c1, "cnt")
			wantInt(fm.name+": source cnt() #2 before transfer", f, 2)
			if err := c2.Set("slot", fm.mk(f)); err != nil {
				skip("Set(slot) with %s: %v", fm.name, err)
			}
			d := idx(get(c2, "slot"), fm.path...)
			wantInt(fm.name+": destination element, first call (captured k was 2 at transfer)", d, 3)
			wantInt(fm.name+": destination element, second call", d, 4)
			wantInt(fm.name+": source function after destination calls", f, 3)
		}
		// composite taken from a script global, deep paths
		c1 := run(cloneScript, nil, nil)
		c2 := run(cloneScript, nil, nil)
		paths := [][]interface{}{{0}, {1, "m"}, {1, "deep", 0}}
		for _, p := range paths {
			wantInt(fmt.Sprintf("source arr%v() before transfer", p), idx(get(c1, "arr"), p...), 1)
		}
		if err := c2.Set("slot", get(c1, "arr")); err != nil {
			skip("Set: %v", err)
		}
		for _, p := range paths {
			wantInt(fmt.Sprintf("destination arr%v() #1 (captured 1 at transfer)", p), idx(get(c2, "slot"), p...), 2)
			wantInt(fmt.Sprintf("destination arr%v() #2", p), idx(get(c2, "slot"), p...), 3)
		}
		for _, p := range paths {
			wantInt(fmt.Sprintf("source arr%v() unaffected by destination calls", p), idx(get(c1, "arr"), p...), 2)
		}
	case "r12":
		c := run(cloneScript+`
data := [1, [2, 3], {k: [4]}]`, nil, nil)
		cnt := get(c, "cnt")
		if _, ok := cnt.(*tengo.CompiledFunction); !ok {
			fail("Compiled.Get(\"cnt\").Object() should still be a *tengo.CompiledFunction, got %T", cnt)
		}
		if !cnt.CanCall() || cnt.TypeName() != "compiled-function" || cnt.String() != "<compiled-function>" {
			fail("callable object API changed: CanCall=%v TypeName=%q String=%q", cnt.CanCall(), cnt.TypeName(), cnt.String())
		}
		if _, ok := c.Get("cnt").Value().(tengo.Object); !ok {
			fail("Variable.Value() of a function should still be the Object itself")
		}
		cp, ok := cnt.Copy().(*tengo.CompiledFunction)
		if !ok || cp.NumParameters != cnt.(*tengo.CompiledFunction).NumParameters {
			fail("CompiledFunction.Copy() should still return a *CompiledFunction with the same parameters")
		}
		c2 := c.Clone()
		a2 := idx(get(c2, "data"), 1, 0)
		a2.(*tengo.Int).Value = 99
		d1 := c.Get("data").Value().([]interface{})
		if d1[1].([]interface{})[0].(int64) != 2 {
			fail("Clone() no longer isolates plain array data: source changed to %v", d1)
		}
		if err := c2.Set("data", []interface{}{1}); err != nil {
			fail("Set on clone: %v", err)
		}
		if len(c.Get("data").Array()) != 3 {
			fail("Set on clone changed the source's data")
		}
		// the script itself still runs closures in-script
		wantGlobalInt("in-script closure call result", c, "r", 1)
		wantGlobalInt("in-script global call result", c, "r2", 1)
		// Compiled.Run twice still works and re-executes
		if err := c.Run(); err != nil {
			fail("running a compiled script a second time failed: %v", err)
		}
		wantGlobalInt("after second Run", c, "r", 1)
	default:
		skip("unknown case")
	}
	fmt.Println("ok")
}

const cloneScript = `
n := 0
bump := func() { n += 1; return n }
mk := func() { k := 0; return func() { k += 1; return k } }
cnt := mk()
arr := [mk(), {m: mk(), deep: [mk()]}]
slot := undefined
useit := func() { return cnt() }
r := cnt()
r2 := bump()
`
