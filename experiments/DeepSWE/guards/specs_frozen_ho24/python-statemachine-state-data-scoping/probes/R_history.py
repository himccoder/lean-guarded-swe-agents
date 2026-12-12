from h import *
from statemachine import State, StateChart, HistoryState

class M(StateChart):
    catch_errors_as_events = False
    outside = State(initial=True)

    class comp(State.Compound, data={"cd": 0}):
        class sub(State.Compound, data={"sd": 0}):
            s1 = State(initial=True, data={"v": 1})
            s2 = State(data={"w": 1})
            nxt = s1.to(s2)
        other = State(data={"o": 1})
        hs = HistoryState()
        hd = HistoryState(type="deep")
        to_other = sub.to(other)

    enter = outside.to(comp)
    leave = comp.to(outside)
    back_deep = outside.to(comp.hd)
    back_shallow = outside.to(comp.hs)

def main():
    need_data_kw()

    # A: deep history restores nested leaf and ancestor data snapshots
    sm = M(); sm.enter(); sm.nxt()
    sm.set_state_data(sm.s2, "w", 42)
    sm.set_state_data(sm.sub, "sd", 7)
    sm.leave()
    check(sm.get_state_data(sm.s2) is None, "after leaving comp, get_state_data(s2) expected None")
    sm.back_deep()
    check("s2" in sm.configuration_values, "deep history should re-enter s2, configuration is %r" % (list(sm.configuration_values),))
    got = sm.get_state_data(sm.s2)
    check(got is not None and got.get("w") == 42, "deep history: s2's data expected {'w': 42} restored from the saved snapshot, got %r" % (got,))
    got = sm.get_state_data(sm.sub)
    check(got is not None and got.get("sd") == 7, "deep history: sub's data expected {'sd': 7} restored from the saved snapshot, got %r" % (got,))

    # B: shallow history, direct child (atomic) gets its snapshot back
    sm = M(); sm.enter(); sm.to_other()
    sm.set_state_data(sm.other, "o", 5)
    sm.leave()
    sm.back_shallow()
    check("other" in sm.configuration_values, "shallow history should re-enter `other`, configuration is %r" % (list(sm.configuration_values),))
    got = sm.get_state_data(sm.other)
    check(got is not None and got.get("o") == 5, "shallow history: direct child `other` expected data {'o': 5} restored from the snapshot, got %r" % (got,))

    # B2: deep history of the same atomic direct child
    sm = M(); sm.enter(); sm.to_other()
    sm.set_state_data(sm.other, "o", 5)
    sm.leave()
    sm.back_deep()
    got = sm.get_state_data(sm.other)
    check(got is not None and got.get("o") == 5, "deep history: `other` expected data {'o': 5} restored, got %r" % (got,))

    # C: shallow history restores direct child `sub` data; its own child s1 starts from defaults
    sm = M(); sm.enter(); sm.nxt()
    sm.set_state_data(sm.s2, "w", 42)
    sm.set_state_data(sm.sub, "sd", 7)
    sm.leave()
    sm.back_shallow()
    check("s1" in sm.configuration_values, "shallow history re-enters sub from its initial state s1, configuration is %r" % (list(sm.configuration_values),))
    got = sm.get_state_data(sm.sub)
    check(got is not None and got.get("sd") == 7, "shallow history: direct child sub expected data {'sd': 7} restored, got %r" % (got,))
    got = sm.get_state_data(sm.s1)
    check(got is not None and got.get("v") == 1, "shallow history: s1 is not a direct child of comp, expected default data {'v': 1}, got %r" % (got,))

    # D: leaving and re-entering without history resets everything
    sm = M(); sm.enter(); sm.nxt()
    sm.set_state_data(sm.sub, "sd", 7)
    sm.leave(); sm.enter()
    got = sm.get_state_data(sm.sub)
    check(got is not None and got.get("sd") == 0, "re-entering comp without history: sub's data expected reset to {'sd': 0}, got %r" % (got,))

guarded(main)
