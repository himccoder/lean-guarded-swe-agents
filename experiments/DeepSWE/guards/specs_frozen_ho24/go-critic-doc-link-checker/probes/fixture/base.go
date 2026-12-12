package fx

import "fx/other"

type Local struct {
	LField int
	other.Embedded
}

func (Local) LM() {}

type Iface interface{ IM() }

func Helper() {}

var Var int

type Ptr struct{ *other.Embedded }
