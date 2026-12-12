from h import *
from statemachine import State, StateChart

def main():
    need_data_kw()
    class M(StateChart):
        a = State(initial=True, data={"zzmarker_alpha": 1, "zzmarker_beta": "text"})
        class comp(State.Compound, data={"zzmarker_gamma": 0}):
            c1 = State(initial=True)
        go = a.to(comp)
    from statemachine.contrib.diagram import DotGraphMachine, MermaidGraphMachine
    outs = {}
    outs["dot"] = DotGraphMachine(M)().to_string()
    outs["mermaid"] = MermaidGraphMachine(M)()
    for fmt in ("dot", "mermaid"):
        o = outs[fmt]
        miss = [k for k in ("zzmarker_alpha", "zzmarker_beta", "zzmarker_gamma") if k in o]
        outs[fmt + "_hits"] = miss
    if not any(outs[f + "_hits"] for f in ("dot", "mermaid")):
        fail("diagram output (DotGraphMachine(M)().to_string() and MermaidGraphMachine(M)()) for a machine with states declaring data={'zzmarker_alpha': 1, ...} does not mention any data variable name; diagrams must annotate state data variables")
    for f in ("dot", "mermaid"):
        h = outs[f + "_hits"]
        if h and len(h) < 3:
            fail("%s diagram annotates only %r of the data variables 'zzmarker_alpha', 'zzmarker_beta' (state a) and 'zzmarker_gamma' (compound comp)" % (f, h))

guarded(main)
