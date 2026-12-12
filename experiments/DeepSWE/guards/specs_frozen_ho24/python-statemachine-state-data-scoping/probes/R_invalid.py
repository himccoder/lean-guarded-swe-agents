from h import *
from statemachine import State, StateChart
from statemachine.exceptions import InvalidDefinition

def attempt(label, build):
    """build() may raise at DataVar/State construction or when the class is created."""
    try:
        build()
    except InvalidDefinition:
        return
    except TypeError as e:
        if "data" in str(e) and "keyword" in str(e):
            fail("State does not accept the data keyword: %s" % e)
        fail("%s: expected InvalidDefinition, got TypeError: %s" % (label, e))
    except Exception as e:
        fail("%s: expected InvalidDefinition, got %s: %s" % (label, type(e).__name__, e))
    fail("%s: expected InvalidDefinition, but nothing was raised" % label)

def main():
    def list_data():
        s = State(initial=True, data=[("k", 1)])
        class M(StateChart):
            a = s
        M()
    attempt("State(data=[('k', 1)]) (data must be a dict)", list_data)

    def str_data():
        s = State(initial=True, data="abc")
        class M(StateChart):
            a = s
        M()
    attempt("State(data='abc') (data must be a dict)", str_data)

    def int_key():
        s = State(initial=True, data={1: "a"})
        class M(StateChart):
            a = s
        M()
    attempt("State(data={1: 'a'}) (keys must be strings)", int_key)

    def mixed_key():
        s = State(initial=True, data={"ok": 1, 2: "a"})
        class M(StateChart):
            a = s
        M()
    attempt("State(data={'ok': 1, 2: 'a'}) (keys must be strings)", mixed_key)

    def compound_bad():
        class M(StateChart):
            class p(State.Compound, data=[1, 2]):
                c = State(initial=True)
        M()
    attempt("class p(State.Compound, data=[1, 2]) (data must be a dict)", compound_bad)

    try:
        from statemachine import DataVar
    except ImportError as e:
        fail("`from statemachine import DataVar` failed: %s" % e)

    def both():
        dv = DataVar(default=1, factory=list)
        s = State(initial=True, data={"k": dv})
        class M(StateChart):
            a = s
        M()
    try:
        both()
    except TypeError as e:
        skip("cannot construct DataVar(default=..., factory=...): %s" % e)
    except InvalidDefinition:
        pass
    except Exception as e:
        fail("DataVar(default=1, factory=list): expected InvalidDefinition, got %s: %s" % (type(e).__name__, e))
    else:
        fail("DataVar(default=1, factory=list) used in State data: expected InvalidDefinition (default and factory are mutually exclusive), but nothing was raised")

guarded(main)
