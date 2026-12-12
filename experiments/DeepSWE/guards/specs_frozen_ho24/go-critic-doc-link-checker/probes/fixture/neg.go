package fx

import (
	bb "bytes"
	"fx/other"
	. "sort"
	"strings"
)

var _ = strings.ToUpper
var _ = bb.MinRead
var _ = Ints
var _ = other.F

// NLocal refers to [Helper], [Local], [Var], [Iface] and [NLocal].
func NLocal() {} // @NLocal

// NMembers refers to [Local.LM], [Local.LField], [Iface.IM] and [Local.EMethod].
func NMembers() {} // @NMembers

// NEmbedded refers to [Ptr.EMethod], [other.T.EMethod],
// [other.T.Field], [other.T.M], [other.I.IM] and [other.PE.EMethod].
func NEmbedded() {} // @NEmbedded

// NQualified refers to [strings.ToUpper], [strings.Builder],
// [strings.Builder.String], [other.F], [other.V] and [other.T].
func NQualified() {} // @NQualified

// NAlias refers to [bb.Buffer], [bb.MinRead] and [bb.Buffer.Len].
func NAlias() {} // @NAlias

// NDot refers to [Ints] and [Sort].
func NDot() {} // @NDot

// NBuiltin refers to [len], [string], [error], [nil], [any], [int], [append] and [true].
func NBuiltin() {} // @NBuiltin

// NNotLinks has [some text], [a b], [x-y], [1], [], [a,b], [foo bar.Baz]
// and [Missing text] in it.
func NNotLinks() {} // @NNotLinks

// NURL has a [link text] reference.
//
// [link text]: https://example.com/
func NURL() {} // @NURL

// NCode has code:
//
//	var x = a[Missing]
func NCode() {} // @NCode

// NMeth is on a type.
//
// See [Local] and [Local.LM].
func (Local) NMeth() {} // @NMeth

// NType is a type. See [Helper].
type NType struct { // @NType
	// NField has [Local.LField].
	NField int
}
