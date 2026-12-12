package fx

import (
	bb "bytes"
	"fx/other"
	"strings"
)

var _ = strings.ToUpper
var _ = bb.MinRead
var _ = other.F

// PUnknown refers to [Missing].
func PUnknown() {} // @PUnknown

// PStdMissing refers to [strings.Nope].
func PStdMissing() {} // @PStdMissing

// PAliasMissing refers to [bb.Nope].
func PAliasMissing() {} // @PAliasMissing

// PLocalMember refers to [Local.Nope].
func PLocalMember() {} // @PLocalMember

// PLocalType refers to [Nope.M].
func PLocalType() {} // @PLocalType

// PPkgMember refers to [other.T.Nope].
func PPkgMember() {} // @PPkgMember

// PPkgType refers to [other.Nope.M].
func PPkgType() {} // @PPkgType

// PNotType refers to [Helper.M].
func PNotType() {} // @PNotType

// PNotTypeQ refers to [other.F.M].
func PNotTypeQ() {} // @PNotTypeQ

// PNotTypeVar refers to [Var.M].
func PNotTypeVar() {} // @PNotTypeVar

// PNoImport refers to [fmt.Println], but this file does not import fmt.
func PNoImport() {} // @PNoImport

// PIface refers to [other.I.Nope].
func PIface() {} // @PIface

// PEmbedMissing refers to [Local.EMethodX].
func PEmbedMissing() {} // @PEmbedMissing

// PMethodDoc is a method.
//
// See [Missing].
func (Local) PMethodDoc() {} // @PMethodDoc

// PTypeDoc refers to [Missing].
type PTypeDoc struct { // @PTypeDoc
	// PFieldDoc refers to [Missing].
	PFieldDoc int // @PFieldDoc
}

// PVarDoc refers to [Missing].
var PVarDoc int // @PVarDoc

// PConstDoc refers to [Missing].
const PConstDoc = 1 // @PConstDoc

// PTwo refers to [Missing1] and
// to [strings.Nope2].
func PTwo() {} // @PTwo
