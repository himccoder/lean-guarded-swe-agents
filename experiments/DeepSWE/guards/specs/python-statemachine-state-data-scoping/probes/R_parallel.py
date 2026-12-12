from h import *
from statemachine import State, StateChart

LOG = {}

class M(StateChart):
    catch_errors_as_events = False

    class par(State.Parallel, data={"pp": 0}):
        class r1(State.Compound, data={"r1d": 1}):
            a1 = State(initial=True, data={"k1": 1, "s": "a1"})
        class r2(State.Compound, data={"r2d": 2}):
            a2 = State(initial=True, data={"k2": 2, "s": "a2"})

    def on_enter_a1(self, state_data):
        LOG["a1"] = dict(state_data)

    def on_enter_a2(self, state_data):
        LOG["a2"] = dict(state_data)

def main():
    need_data_kw()
    sm = M()
    exp1 = {"pp": 0, "r1d": 1, "k1": 1, "s": "a1"}
    exp2 = {"pp": 0, "r2d": 2, "k2": 2, "s": "a2"}
    check(LOG.get("a1") == exp1, "parallel region r1: on_enter_a1(state_data) expected %r (own ancestors only, not the sibling region's data), got %r" % (exp1, LOG.get("a1")))
    check(LOG.get("a2") == exp2, "parallel region r2: on_enter_a2(state_data) expected %r (own ancestors only, not the sibling region's data), got %r" % (exp2, LOG.get("a2")))
    check(sm.get_state_data(sm.a1) == {"k1": 1, "s": "a1"} or sm.get_state_data(sm.a1) == exp1,
          "get_state_data(a1) expected a1's data, got %r" % (sm.get_state_data(sm.a1),))

guarded(main)
