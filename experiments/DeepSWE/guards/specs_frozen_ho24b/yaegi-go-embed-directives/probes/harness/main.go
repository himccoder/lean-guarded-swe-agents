// Guard harness: runs an interpreted Go program from a directory used as the interpreter's source filesystem.
// usage: harness <rootdir> <entry path relative to root> [eval|evalsrc]
package main

import (
	"fmt"
	"os"

	"github.com/traefik/yaegi/interp"
	"github.com/traefik/yaegi/stdlib"
)

func main() {
	root, entry := os.Args[1], os.Args[2]
	code := 0
	func() {
		defer func() {
			if r := recover(); r != nil {
				fmt.Fprintf(os.Stderr, "EVALERR: panic: %v\n", r)
				code = 3
			}
		}()
		i := interp.New(interp.Options{
			SourcecodeFilesystem: os.DirFS(root),
			Stdout:               os.Stdout,
			Stderr:               os.Stderr,
			GoPath:               "./_pkg",
		})
		if err := i.Use(stdlib.Symbols); err != nil {
			fmt.Fprintf(os.Stderr, "HARNESSERR: %v\n", err)
			code = 4
			return
		}
		if _, err := i.EvalPath(entry); err != nil {
			fmt.Fprintf(os.Stderr, "EVALERR: %v\n", err)
			code = 3
		}
	}()
	os.Exit(code)
}
