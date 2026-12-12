from h import *
from statemachine import State, StateChart

def main():
    need_data_kw()
    try:
        from statemachine import DataVar, DataChangeInfo  # noqa
    except ImportError as e:
        fail("`from statemachine import DataVar, DataChangeInfo` failed: %s" % e)

    try:
        dv_default = DataVar(default=5)
        dv_factory = DataVar(factory=list)
    except TypeError as e:
        skip("cannot construct DataVar(default=...) / DataVar(factory=...): %s" % e)

    class M(StateChart):
        a = State(initial=True, data={
            "plain": 1,
            "dv_default": dv_default,
            "dv_factory": dv_factory,
            "callable_list": list,
            "callable_lambda": lambda: {"k": [1]},
        })
        b = State()
        go = a.to(b)
        back = b.to(a)

    sm = M()
    d = sm.get_state_data(sm.a)
    exp = {"plain": 1, "dv_default": 5, "dv_factory": [], "callable_list": [], "callable_lambda": {"k": [1]}}
    check(d == exp, "data with DataVar(default=5), DataVar(factory=list), plain callables `list` and `lambda: {'k': [1]}`: expected %r on entry, got %r" % (exp, d))
    first = {k: v for k, v in d.items()}
    d["dv_factory"].append("x")
    d["callable_list"].append("y")
    d["callable_lambda"]["k"].append(2)
    sm.go()
    sm.back()
    d2 = sm.get_state_data(sm.a)
    check(d2 == exp, "re-entering a: factory-produced values must be fresh per entry; expected %r, got %r" % (exp, d2))
    check(d2["dv_factory"] is not first["dv_factory"] and d2["callable_list"] is not first["callable_list"],
          "re-entering a reused the same factory-produced objects instead of calling the factory again")
    other = M()
    o = other.get_state_data(other.a)
    check(o["dv_factory"] is not d2["dv_factory"] and o["callable_list"] is not d2["callable_list"],
          "two machine instances share a factory-produced object")

    # type + factory/default combination is accepted
    for kw in ("type", "type_", "typ"):
        try:
            dv = DataVar(**{kw: list, "factory": list})
            break
        except TypeError:
            dv = None
    if dv is None:
        skip("could not find DataVar's keyword for the type constraint (tried type, type_, typ)")

    class N(StateChart):
        a = State(initial=True, data={"v": dv})
    n = N()
    check(n.get_state_data(n.a) == {"v": []}, "DataVar(type=list, factory=list) in data: expected {'v': []}, got %r" % (n.get_state_data(n.a),))

guarded(main)
