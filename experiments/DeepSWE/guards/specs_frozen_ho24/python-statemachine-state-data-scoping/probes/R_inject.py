from h import *
from statemachine import State, StateChart

LOG = []

class M(StateChart):
    catch_errors_as_events = False

    class p(State.Compound, data={"pk": 1, "shared": "parent"}):
        c1 = State(initial=True, data={"ck": 2, "shared": "child"})
        c2 = State(data={"ck2": 3})
        go = c1.to(c2)
    out = State(final=True)
    leave = p.to(out)

    def on_enter_p(self, state_data):
        LOG.append(("enter_p", dict(state_data)))

    def on_enter_c1(self, state_data):
        LOG.append(("enter_c1", dict(state_data)))

    def on_exit_c1(self, state_data):
        LOG.append(("exit_c1", dict(state_data)))

    def on_enter_c2(self, state_data, source, target, event_data):
        LOG.append(("enter_c2", dict(state_data), source.id, target.id, event_data is not None))

    def on_exit_c2(self, state_data):
        LOG.append(("exit_c2", dict(state_data)))

def find(name):
    r = [e for e in LOG if e[0] == name]
    return r[-1] if r else None

def main():
    need_data_kw()
    sm = M()
    e = find("enter_p")
    check(e is not None and e[1] == {"pk": 1, "shared": "parent"},
          "on_enter_p(state_data): expected {'pk': 1, 'shared': 'parent'} (data declared on compound state p via class keyword), got %r" % (e[1] if e else "callback not called with state_data",))
    e = find("enter_c1")
    exp = {"pk": 1, "shared": "child", "ck": 2}
    check(e is not None and e[1] == exp,
          "on_enter_c1(state_data): expected parent data merged with child data, child shadowing parent on collision: %r, got %r" % (exp, e[1] if e else None))
    sm.go()
    e = find("exit_c1")
    check(e is not None and e[1] == exp, "on_exit_c1(state_data): data must still be available on exit; expected %r, got %r" % (exp, e[1] if e else None))
    e = find("enter_c2")
    exp2 = {"pk": 1, "shared": "parent", "ck2": 3}
    check(e is not None and e[1] == exp2, "on_enter_c2(state_data): expected %r, got %r" % (exp2, e[1] if e else None))
    check(e[2:] == ("c1", "c2", True), "on_enter_c2(state_data, source, target, event_data): existing params must keep working; expected source=c1 target=c2 event_data set, got %r" % (e[2:],))
    sm.leave()
    e = find("exit_c2")
    check(e is not None and e[1] == exp2, "on_exit_c2(state_data): expected %r, got %r" % (exp2, e[1] if e else None))
    check(sm.get_state_data(sm.p) is None and sm.get_state_data(sm.c2) is None,
          "after leaving compound p, get_state_data(p) and get_state_data(c2) expected None")

guarded(main)
