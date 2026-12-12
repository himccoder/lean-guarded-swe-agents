import os, sys, pickle
from h import *

def main():
    tmp = os.environ.get("GUARD_TMP") or "/tmp"
    modpath = os.path.join(tmp, "guard_pickle_mod")
    os.makedirs(modpath, exist_ok=True)
    with open(os.path.join(modpath, "guard_pk_machine.py"), "w") as f:
        f.write('''
from statemachine import State, StateChart

class PM(StateChart):
    catch_errors_as_events = False
    a = State(initial=True, data={"x": 1, "items": []})
    class comp(State.Compound, data={"pk": 5}):
        c1 = State(initial=True, data={"ck": 2})
        c2 = State(data={"ck2": 3})
        step = c1.to(c2)
    go = a.to(comp)
    back = comp.to(a)
''')
    sys.path.insert(0, modpath)
    need_data_kw()
    from guard_pk_machine import PM
    sm = PM()
    sm.set_state_data(sm.a, "x", 11)
    sm.go()
    sm.step()
    sm.set_state_data(sm.c2, "ck2", 33)
    sm.set_state_data(sm.comp, "pk", 55)
    try:
        sm2 = pickle.loads(pickle.dumps(sm))
    except Exception as e:
        fail("pickle.loads(pickle.dumps(sm)) of a machine with state data failed: %s: %s" % (type(e).__name__, e))
    check(set(sm2.configuration_values) == {"comp", "c2"}, "after pickle round trip, configuration expected {'comp', 'c2'}, got %r" % (set(sm2.configuration_values),))
    got = sm2.get_state_data(sm2.c2)
    check(got == {"ck2": 33}, "after pickle round trip, get_state_data(c2) expected the pickled value {'ck2': 33}, got %r" % (got,))
    got = sm2.get_state_data(sm2.comp)
    check(got == {"pk": 55}, "after pickle round trip, get_state_data(comp) expected {'pk': 55}, got %r" % (got,))
    check(sm2.get_state_data(sm2.a) is None, "after pickle round trip, get_state_data(a) (inactive) expected None, got %r" % (sm2.get_state_data(sm2.a),))
    sm2.back()
    sm2.go()
    got = sm2.get_state_data(sm2.c1)
    check(got is not None and got.get("ck") == 2 and sm2.get_state_data(sm2.comp) == {"pk": 5},
          "after pickle round trip, leaving and re-entering comp must reset data to the defaults; got c1=%r comp=%r" % (got, sm2.get_state_data(sm2.comp)))
    # the original is unaffected
    check(sm.get_state_data(sm.c2) == {"ck2": 33}, "the original machine's data changed after pickling/unpickling its copy")

guarded(main)
