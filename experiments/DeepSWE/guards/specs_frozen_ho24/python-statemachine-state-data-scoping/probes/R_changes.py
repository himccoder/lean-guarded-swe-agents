from h import *
from statemachine import State, StateChart

CAP = {}

class M(StateChart):
    catch_errors_as_events = False
    a = State(initial=True, data={"x": 1})
    b = State(data={"y": 2})
    go = a.to(b)
    back = b.to(a)

    def on_enter_b(self):
        self.set_state_data(self.b, "y", 20)
        CAP["b"] = [(c.state_id, c.key, c.old_value, c.new_value) for c in self.get_data_changes()]

    def on_enter_a(self):
        if not CAP.get("armed"):
            return
        self.set_state_data(self.a, "x", 3)
        CAP["a"] = [(c.state_id, c.key, c.old_value, c.new_value) for c in self.get_data_changes()]

def main():
    need_data_kw()
    try:
        from statemachine import DataChangeInfo  # noqa
    except ImportError as e:
        fail("`from statemachine import DataChangeInfo` failed: %s" % e)
    sm = M()
    need_method(sm, "get_data_changes")
    sm.go()
    got = CAP.get("b")
    check(got is not None and ("b", "y", 2, 20) in got,
          "inside the macrostep that handled `go`, after set_state_data(b, 'y', 20) in on_enter_b, get_data_changes() expected a record (state_id='b', key='y', old_value=2, new_value=20), got %r" % (got,))
    CAP["armed"] = True
    sm.back()
    got = CAP.get("a")
    check(got is not None and ("a", "x", 1, 3) in got,
          "inside the macrostep that handled `back`, after set_state_data(a, 'x', 3) in on_enter_a, get_data_changes() expected a record (state_id='a', key='x', old_value=1, new_value=3), got %r" % (got,))
    check(("b", "y", 2, 20) not in got,
          "get_data_changes() must be cleared at each macrostep boundary; the macrostep for `back` still reports the previous macrostep's change ('b', 'y', 2, 20): %r" % (got,))

guarded(main)
