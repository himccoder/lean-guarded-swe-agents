from h import *
from statemachine import State, StateChart

class M(StateChart):
    catch_errors_as_events = False
    class p(State.Compound, data={"pk": 1}):
        c1 = State(initial=True, data={"ck": 2})
        c2 = State(data={"ck2": 3})
        go = c1.to(c2)
    out = State(final=True)
    leave = p.to(out)

def main():
    need_data_kw()
    sm = M()
    need_method(sm, "state_data_values")
    v = sm.state_data_values
    check(isinstance(v, dict), "state_data_values expected a dict keyed by state id, got %s" % type(v).__name__)
    check("p" in v and "c1" in v, "state_data_values expected entries for the active states 'p' and 'c1' (keyed by state id), got keys %r" % (list(v),))
    check(v["p"].get("pk") == 1 and v["c1"].get("ck") == 2, "state_data_values expected p -> {'pk': 1} and c1 -> {'ck': 2}, got %r" % (v,))
    check("c2" not in v, "state_data_values must only contain active states; c2 is inactive but present: %r" % (v,))
    v.clear()
    v2 = sm.state_data_values
    check("p" in v2 and "c1" in v2, "state_data_values must return a snapshot: clearing the returned dict changed the next call's result: %r" % (v2,))
    sm.go()
    v = sm.state_data_values
    check("c1" not in v and "c2" in v and v["c2"].get("ck2") == 3, "after c1 -> c2, state_data_values expected c2 present and c1 absent, got %r" % (v,))
    sm.leave()
    v = sm.state_data_values
    check("p" not in v and "c2" not in v and "c1" not in v, "after leaving p, state_data_values expected no entries for p/c1/c2, got %r" % (v,))

guarded(main)
