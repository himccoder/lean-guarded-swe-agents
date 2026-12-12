from h import *
from statemachine import State, StateChart
from statemachine.exceptions import InvalidDefinition

def expect_invalid(label, fn):
    try:
        fn()
    except InvalidDefinition:
        return
    except Exception as e:
        fail("%s: expected InvalidDefinition, got %s: %s" % (label, type(e).__name__, e))
    fail("%s: expected InvalidDefinition, but nothing was raised" % label)

def main():
    need_data_kw()
    try:
        from statemachine import DataVar
    except ImportError as e:
        fail("`from statemachine import DataVar` failed: %s" % e)
    dv = None
    for kw in ("type", "type_", "typ"):
        try:
            dv = DataVar(**{kw: int, "default": 0})
            break
        except TypeError:
            pass
    if dv is None:
        skip("could not find DataVar's keyword for the type constraint (tried type, type_, typ)")

    class M(StateChart):
        catch_errors_as_events = False
        a = State(initial=True, data={"x": 1, "n": dv})
        b = State(data={"y": 2})
        go = a.to(b)

    sm = M()
    need_method(sm, "set_state_data")
    sm.set_state_data(sm.a, "x", 2)
    check(sm.get_state_data(sm.a)["x"] == 2, "set_state_data(a, 'x', 2): expected stored value 2, got %r" % (sm.get_state_data(sm.a),))
    sm.set_state_data(sm.a, "n", 5)
    check(sm.get_state_data(sm.a)["n"] == 5, "set_state_data(a, 'n', 5) for DataVar(type=int): expected stored value 5, got %r" % (sm.get_state_data(sm.a),))
    expect_invalid("set_state_data(a, 'n', 'five') on a DataVar(type=int) key", lambda: sm.set_state_data(sm.a, "n", "five"))
    check(sm.get_state_data(sm.a)["n"] == 5, "a rejected set_state_data must leave the value unchanged: n expected 5, got %r" % (sm.get_state_data(sm.a)["n"],))
    expect_invalid("set_state_data(a, 'undeclared', 1) (key not declared in a's data)", lambda: sm.set_state_data(sm.a, "undeclared", 1))
    expect_invalid("set_state_data(b, 'y', 3) while b is not active", lambda: sm.set_state_data(sm.b, "y", 3))
    sm.go()
    expect_invalid("set_state_data(a, 'x', 3) after leaving a", lambda: sm.set_state_data(sm.a, "x", 3))
    sm.set_state_data(sm.b, "y", 9)
    check(sm.get_state_data(sm.b) == {"y": 9}, "set_state_data(b, 'y', 9) while b is active: expected {'y': 9}, got %r" % (sm.get_state_data(sm.b),))

guarded(main)
