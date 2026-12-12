package main

import (
	"context"
	"fmt"
	"os"
	"strings"

	"github.com/open-policy-agent/opa/v1/ast"
	"github.com/open-policy-agent/opa/v1/rego"
)

// usage: partialgo <direct|reuse> <module.rego> <query> [unknown ...]
func main() {
	mode, file, query := os.Args[1], os.Args[2], os.Args[3]
	unknowns := os.Args[4:]
	src, err := os.ReadFile(file)
	if err != nil {
		fmt.Println("ERR read", err)
		os.Exit(3)
	}
	ctx := context.Background()
	var pq *rego.PartialQueries
	if mode == "direct" {
		pq, err = rego.New(rego.Query(query), rego.Module("p.rego", string(src)), rego.Unknowns(unknowns)).Partial(ctx)
	} else {
		pr, e := rego.New(rego.Query(query), rego.Module("p.rego", string(src)), rego.Unknowns(unknowns)).PartialResult(ctx)
		if e != nil {
			fmt.Println("ERR partialresult", e)
			os.Exit(3)
		}
		pq, err = pr.Rego(rego.Unknowns(unknowns)).Partial(ctx)
	}
	if err != nil {
		fmt.Println("ERR partial", err)
		os.Exit(3)
	}
	var sb strings.Builder
	for i, q := range pq.Queries {
		fmt.Fprintf(&sb, "# Query %d\n%s\n", i+1, q.String())
	}
	for i, m := range pq.Support {
		fmt.Fprintf(&sb, "# Module %d\n%s\n", i+1, m.String())
	}
	callLeak, tmpl := false, false
	check := func(x any) {
		ast.WalkTerms(x, func(t *ast.Term) bool {
			switch v := t.Value.(type) {
			case ast.Call:
				if len(v) > 0 && v[0].Equal(ast.RefTerm(ast.VarTerm("internal"), ast.StringTerm("template_string"))) {
					callLeak = true
				}
			case ast.Ref:
				if v.String() == "internal.template_string" {
					callLeak = true
				}
			case *ast.TemplateString:
				tmpl = true
			}
			return false
		})
	}
	for _, q := range pq.Queries {
		check(q)
	}
	for _, m := range pq.Support {
		check(m)
	}
	fmt.Printf("AST_LEAK=%v\nAST_TEMPLATE=%v\n", callLeak, tmpl)
	fmt.Print(sb.String())
}
