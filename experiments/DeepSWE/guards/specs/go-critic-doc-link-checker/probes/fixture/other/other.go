package other

type Embedded struct{}

func (Embedded) EMethod() {}

type T struct {
	Field int
	Embedded
}

func (T) M() {}

type PE struct{ *Embedded }

type I interface{ IM() }

func F() {}

var V int
