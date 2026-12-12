from h import *
from statemachine import State, StateChart

LOG = []

class M(StateChart):
    catch_errors_as_events = False
    a = State(initial=True, data={"x": 1})
    b = State(data={"y": 2})
    go = a.to(b)
    back = b.to(a)

    def on_exit_a(self, state_data):
        LOG.append(("exit_a", dict(state_data), dict(self.get_state_data(self.a) or {"MISSING": 1})))

    def on_enter_b(self, state_data):
        LOG.append(("enter_b", dict(state_data), dict(self.get_state_data(self.b) or {"MISSING": 1})))

    def on_exit_b(self, state_data):
        LOG.append(("exit_b", dict(state_data), dict(self.get_state_data(self.b) or {"MISSING": 1})))

def main():
    need_data_kw()
    sm = M()
    need_method(sm, "set_state_data")
    sm.set_state_data(sm.a, "x", 7)
    check(sm.get_state_data(sm.a)["x"] == 7, "set_state_data(a, 'x', 7): get_state_data(a)['x'] expected 7, got %r" % (sm.get_state_data(sm.a),))
    sm.go()
    e = [l for l in LOG if l[0] == "exit_a"]
    check(e and e[0][1] == {"x": 7} and e[0][2] == {"x": 7},
          "on_exit_a: data must still be present and keep the value set while a was active; expected state_data and get_state_data(a) == {'x': 7}, got %r" % (e[0][1:] if e else "callback not run",))
    e = [l for l in LOG if l[0] == "enter_b"]
    check(e and e[0][1] == {"y": 2} and e[0][2] == {"y": 2},
          "on_enter_b: data must already be initialized during on_enter; expected {'y': 2} both via state_data and get_state_data(b), got %r" % (e[0][1:] if e else "callback not run",))
    check(sm.get_state_data(sm.a) is None, "after a exited, get_state_data(a) expected None")

guarded(main)
