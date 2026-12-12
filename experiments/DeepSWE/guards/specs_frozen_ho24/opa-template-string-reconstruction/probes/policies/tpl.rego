package q

a := $"x={input.x} y={input.y}"
calc := $"v={input.x + 1}"
mix := $"k={data.known.k} u={input.u}"
neg if { $"id={input.id}" == "id=7" }
f(x) := $"a={x}-{input.y}"
fr := f(input.z)
multi contains v if { v := $"m1={input.a}" }
multi contains v if { v := $"m2={input.b}" }
nest := $"o={input.a} i={$"in={input.b} e={1+1}"} tail"
lit := $"multi {input.a}\nline \{brace}"
ml := $`raw {input.a} line
two`
plain := input.x + 1
known := $"k={data.known.k}"
