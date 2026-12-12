from h import *
from statemachine import State, StateChart, StateMachine

LOG = []

def main():
    # State's existing positional parameters keep their order
    s = State("Draft", "draft_value", True)
    check(s.name == "Draft" and s.value == "draft_value" and s.initial is True,
          "State('Draft', 'draft_value', True) must keep (name, value, initial) positional order; got name=%r value=%r initial=%r" % (s.name, s.value, s.initial))
    s = State("Done", None, False, True)
    check(s.final is True, "State('Done', None, False, True) must keep `final` as the 4th positional parameter; got final=%r" % (s.final,))

    class Plain(StateChart):
        catch_errors_as_events = False
        a = State(initial=True)
        class comp(State.Compound):
            c1 = State(initial=True)
            c2 = State()
            nxt = c1.to(c2)
        done = State(final=True)
        go = a.to(comp)
        fin = comp.to(done)

        def on_enter_c2(self, event, source, target, event_data, model, machine, transition, state, extra=None):
            LOG.append(("c2", event, source.id, target.id, extra, machine is self, event_data.event.id))

        def after_go(self, source, target):
            LOG.append(("after_go", source.id, target.id))

    sm = Plain()
    sm.go()
    sm.send("nxt", extra="kw")
    check(("after_go", "a", "comp") in LOG, "after_go(source, target) expected ('a','comp'); LOG=%r" % (LOG,))
    e = [l for l in LOG if l[0] == "c2"]
    check(e and e[0][2:5] == ("c1", "c2", "kw") and e[0][5] is True and e[0][6] == "nxt",
          "on_enter_c2 with existing params (event, source, target, event_data, model, machine, transition, state) plus a user kwarg must keep working on a machine without data; got %r" % (e,))
    sm.fin()
    check(set(sm.configuration_values) == {"done"}, "machine without data: expected configuration {'done'}, got %r" % (set(sm.configuration_values),))

    class Legacy(StateMachine):
        red = State(initial=True)
        green = State()
        cycle = red.to(green) | green.to(red)
    l = Legacy()
    l.cycle(); l.cycle()
    check(l.current_state.id == "red", "StateMachine with plain states: cycle twice expected red, got %r" % (l.current_state.id,))

guarded(main)
