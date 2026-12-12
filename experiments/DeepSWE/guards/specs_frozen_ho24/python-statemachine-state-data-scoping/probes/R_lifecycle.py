from h import *
from statemachine import State, StateChart

def main():
    need_data_kw()

    class M(StateChart):
        a = State(initial=True, data={"x": 1, "items": []})
        b = State(data={"y": 2})
        c = State()
        go = a.to(b)
        back = b.to(a)
        again = a.to.itself()
        skip_ = a.to(c)

    sm = M()
    need_method(sm, "get_state_data")
    exp_a = {"x": 1, "items": []}
    got = sm.get_state_data(sm.a)
    check(got == exp_a, "after start, get_state_data(a) expected %r (initial state's data defaults), got %r" % (exp_a, got))
    check(sm.get_state_data(sm.b) is None, "get_state_data(b) for an inactive state expected None, got %r" % (sm.get_state_data(sm.b),))

    # mutate in place (nested list), then a self-transition exits and re-enters a: data must be reset
    sm.get_state_data(sm.a)["items"].append(1)
    sm.get_state_data(sm.a)["x"] = 99
    sm.again()
    got = sm.get_state_data(sm.a)
    check(got == exp_a, "after mutating a's data and re-entering a via a self-transition (a.to.itself()), expected the original defaults %r, got %r" % (exp_a, got))

    sm.go()
    check(sm.get_state_data(sm.a) is None, "after leaving a, get_state_data(a) expected None (data removed on exit), got %r" % (sm.get_state_data(sm.a),))
    got = sm.get_state_data(sm.b)
    check(got == {"y": 2}, "after entering b, get_state_data(b) expected {'y': 2}, got %r" % (got,))

    sm.back()
    got = sm.get_state_data(sm.a)
    check(got == exp_a and got["items"] == [], "after a -> b -> a, expected a's data reset to defaults %r, got %r" % (exp_a, got))

    # state without data: leaving to c and back must keep working
    sm.skip_()
    sm.get_state_data(sm.a)  # inactive: no error expected
    check(sm.get_state_data(sm.a) is None, "get_state_data(a) while a is inactive expected None")

    # data is per instance, not shared
    s1, s2 = M(), M()
    d1, d2 = s1.get_state_data(s1.a), s2.get_state_data(s2.a)
    check(d1 is not d2, "two machine instances share the same data dict object for state a")
    d1["items"].append("only-s1")
    d1["x"] = 7
    check(s2.get_state_data(s2.a) == exp_a, "mutating data of one instance changed another instance: second instance has %r, expected %r" % (s2.get_state_data(s2.a), exp_a))
    s1.go()
    s3 = M()
    check(s3.get_state_data(s3.a) == exp_a, "a new instance created after another instance changed/left state a does not start from the declared defaults: got %r" % (s3.get_state_data(s3.a),))
    check(s2.get_state_data(s2.a) == exp_a, "moving instance 1 out of a affected instance 2's data")

guarded(main)
