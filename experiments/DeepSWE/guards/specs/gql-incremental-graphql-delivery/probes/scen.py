"""Scenario probes for session.execute_incremental merge semantics.

Usage: python scen.py <RID>
Each scenario is run through a real transport against a scripted server; by
default over HTTP multipart (AIOHTTPTransport) and WebSocket graphql-transport-ws
(WebsocketsTransport), because the task requires both transports to support
incremental delivery.
"""

import sys

from incr_lib import (
    KIND_LABEL,
    Violation,
    expect_sequence,
    main_guard,
    run,
    run_scenario_all,
    short,
)

BOTH = ("http", "ws")

Q_HERO = """
query HeroQuery {
  hero {
    id
    ... @defer { name }
    friends @stream(initialCount: 1) { name }
  }
}
"""


def hero(**kw):
    return {"hero": kw}


# ------------------------------------------------------------------ R1


def r1():
    payloads = [
        {"data": {"hero": {"id": "1"}}, "hasNext": True},
        {"incremental": [{"data": {"name": "R2-D2"}, "path": ["hero"]}], "hasNext": False},
    ]
    fails = []
    for kind in BOTH:
        try:
            snaps = run(kind, Q_HERO, payloads)
        except Violation as v:
            fails.append(str(v))
            continue
        if not snaps:
            fails.append(
                f"[{KIND_LABEL[kind]}] execute_incremental yielded no result for a "
                "2-payload incremental response"
            )
    return fails


# ------------------------------------------------------------------ R2


def r2():
    payloads = [
        {"data": hero(id="1", friends=[{"name": "Luke"}]), "hasNext": True},
        {"incremental": [{"data": {"name": "R2-D2"}, "path": ["hero"]}], "hasNext": True},
        {
            "incremental": [{"items": [{"name": "Han"}], "path": ["hero", "friends", 1]}],
            "hasNext": False,
        },
    ]
    expected = [
        (hero(id="1", friends=[{"name": "Luke"}]), True),
        (hero(id="1", friends=[{"name": "Luke"}], name="R2-D2"), True),
        (hero(id="1", friends=[{"name": "Luke"}, {"name": "Han"}], name="R2-D2"), False),
    ]
    return run_scenario_all(BOTH, Q_HERO, payloads, expected)


# ------------------------------------------------------------------ R3


def r3():
    payloads = [
        {"data": hero(id="1", friends=[]), "hasNext": True},
        {"incremental": [{"data": {"name": "R2-D2"}, "path": ["hero"]}], "hasNext": True},
        {"incremental": [{"items": [{"name": "Luke"}], "path": ["hero", "friends", 0]}], "hasNext": True},
        {"incremental": [{"data": {"age": 33}, "path": ["hero"]}], "hasNext": False},
    ]
    want = [True, True, True, False]
    fails = []
    for kind in BOTH:
        try:
            snaps = run(kind, Q_HERO, payloads)
        except Violation as v:
            fails.append(str(v))
            continue
        got = [s["has_next"] for s in snaps]
        if len(got) != len(want) or [bool(g) for g in got] != want:
            fails.append(
                f"[{KIND_LABEL[kind]}] .has_next of the yielded results = {got!r}; "
                f"expected {want} (each payload's hasNext)"
            )
    return fails


# ------------------------------------------------------------------ R4


def r4():
    payloads = [
        {"data": hero(id="1", friends=[]), "hasNext": True, "extensions": {"cost": 1}},
        {
            "incremental": [{"data": {"name": "R2-D2"}, "path": ["hero"]}],
            "hasNext": True,
            "extensions": {"cost": 2},
        },
        {"incremental": [{"items": [{"name": "Luke"}], "path": ["hero", "friends", 0]}], "hasNext": True},
        {
            "incremental": [{"data": {"age": 33}, "path": ["hero"]}],
            "hasNext": False,
            "extensions": {"done": True},
        },
    ]
    want = [{"cost": 1}, {"cost": 2}, None, {"done": True}]
    fails = []
    for kind in BOTH:
        try:
            snaps = run(kind, Q_HERO, payloads)
        except Violation as v:
            fails.append(str(v))
            continue
        got = [s["extensions"] for s in snaps]
        bad = len(got) != len(want)
        if not bad:
            for g, w in zip(got, want):
                if w is None:
                    bad |= bool(g)
                else:
                    bad |= g != w
        if bad:
            fails.append(
                f"[{KIND_LABEL[kind]}] .extensions of the yielded results = {short(got)}; "
                f"expected {short(want)} (each payload's own extensions, not "
                "accumulated; None/empty when the payload has none)"
            )
    return fails


# ------------------------------------------------------------------ R5


def r5():
    q = "query { hero { id ... @defer { name height } } ... @defer { total } }"
    payloads = [
        {"data": {"hero": {"id": "1"}, "version": 1}, "hasNext": True},
        {"incremental": [{"data": {"name": "R2-D2", "height": 0.96}, "path": ["hero"]}], "hasNext": True},
        {"incremental": [{"data": {"total": 5}, "path": []}], "hasNext": False},
    ]
    expected = [
        ({"hero": {"id": "1"}, "version": 1}, True),
        ({"hero": {"id": "1", "name": "R2-D2", "height": 0.96}, "version": 1}, True),
        ({"hero": {"id": "1", "name": "R2-D2", "height": 0.96}, "version": 1, "total": 5}, False),
    ]
    return run_scenario_all(BOTH, q, payloads, expected)


# ------------------------------------------------------------------ R6


def r6():
    q = "query { hero { friends @stream(initialCount: 0) { name } } numbers @stream(initialCount: 1) }"
    payloads = [
        {"data": {"hero": {"friends": []}, "numbers": [1]}, "hasNext": True},
        {"incremental": [{"items": [{"name": "Luke"}], "path": ["hero", "friends", 0]}], "hasNext": True},
        {
            "incremental": [{"items": [{"name": "Han"}, {"name": "Leia"}], "path": ["hero", "friends", 1]}],
            "hasNext": True,
        },
        {"incremental": [{"items": [2, 3], "path": ["numbers", 1]}], "hasNext": False},
    ]
    f1 = [{"name": "Luke"}]
    f3 = [{"name": "Luke"}, {"name": "Han"}, {"name": "Leia"}]
    expected = [
        ({"hero": {"friends": []}, "numbers": [1]}, True),
        ({"hero": {"friends": f1}, "numbers": [1]}, True),
        ({"hero": {"friends": f3}, "numbers": [1]}, True),
        ({"hero": {"friends": f3}, "numbers": [1, 2, 3]}, False),
    ]
    return run_scenario_all(BOTH, q, payloads, expected)


# ------------------------------------------------------------------ R8


def r8():
    q = "query { a ... @defer { b } }"
    payloads = [
        {"data": {"a": 1, "obj": {"x": 1}}, "hasNext": True},
        {"incremental": [{"data": {"b": 2}}], "hasNext": True},
        {"incremental": [{"data": {"c": {"d": 4}}}], "hasNext": False},
    ]
    expected = [
        ({"a": 1, "obj": {"x": 1}}, True),
        ({"a": 1, "obj": {"x": 1}, "b": 2}, True),
        ({"a": 1, "obj": {"x": 1}, "b": 2, "c": {"d": 4}}, False),
    ]
    return run_scenario_all(BOTH, q, payloads, expected)


# ------------------------------------------------------------------ R9


def r9():
    q = "query { hero { friends { name ... @defer { id } ships { n ... @defer { speed } } tags @stream(initialCount: 1) } } }"
    init = {
        "hero": {
            "friends": [
                {"name": "Luke", "ships": [{"n": "X-wing"}], "tags": ["a"]},
                {"name": "Han", "ships": [], "tags": []},
            ]
        }
    }
    payloads = [
        {"data": init, "hasNext": True},
        {"incremental": [{"data": {"id": "1002"}, "path": ["hero", "friends", 1]}], "hasNext": True},
        {"incremental": [{"data": {"speed": 100}, "path": ["hero", "friends", 0, "ships", 0]}], "hasNext": True},
        {"incremental": [{"items": ["b", "c"], "path": ["hero", "friends", 0, "tags", 1]}], "hasNext": True},
        {"incremental": [{"items": ["x"], "path": ["hero", "friends", 1, "tags", 0]}], "hasNext": False},
    ]
    s2 = {
        "hero": {
            "friends": [
                {"name": "Luke", "ships": [{"n": "X-wing"}], "tags": ["a"]},
                {"name": "Han", "ships": [], "tags": [], "id": "1002"},
            ]
        }
    }
    s3 = {
        "hero": {
            "friends": [
                {"name": "Luke", "ships": [{"n": "X-wing", "speed": 100}], "tags": ["a"]},
                {"name": "Han", "ships": [], "tags": [], "id": "1002"},
            ]
        }
    }
    s4 = {
        "hero": {
            "friends": [
                {"name": "Luke", "ships": [{"n": "X-wing", "speed": 100}], "tags": ["a", "b", "c"]},
                {"name": "Han", "ships": [], "tags": [], "id": "1002"},
            ]
        }
    }
    s5 = {
        "hero": {
            "friends": [
                {"name": "Luke", "ships": [{"n": "X-wing", "speed": 100}], "tags": ["a", "b", "c"]},
                {"name": "Han", "ships": [], "tags": ["x"], "id": "1002"},
            ]
        }
    }
    expected = [(init, True), (s2, True), (s3, True), (s4, True), (s5, False)]
    return run_scenario_all(BOTH, q, payloads, expected)


# ------------------------------------------------------------------ R10


def r10():
    q = "query { hero { name mood ... @defer { secret name } friends @stream(initialCount: 1) { name } } }"
    payloads = [
        {"data": hero(name="R2", mood=None, friends=[{"name": "Luke"}]), "hasNext": True},
        {"incremental": [{"data": {"secret": None}, "path": ["hero"]}], "hasNext": True},
        {"incremental": [{"items": [None], "path": ["hero", "friends", 1]}], "hasNext": True},
        {"incremental": [{"data": {"name": None}, "path": ["hero"]}], "hasNext": False},
    ]
    expected = [
        (hero(name="R2", mood=None, friends=[{"name": "Luke"}]), True),
        (hero(name="R2", mood=None, friends=[{"name": "Luke"}], secret=None), True),
        (hero(name="R2", mood=None, friends=[{"name": "Luke"}, None], secret=None), True),
        (hero(name=None, mood=None, friends=[{"name": "Luke"}, None], secret=None), False),
    ]
    return run_scenario_all(BOTH, q, payloads, expected)


# ------------------------------------------------------------------ R11


def r11():
    q = "query { version hero { id name ... @defer { name } } ... @defer { version } }"
    payloads = [
        {"data": {"version": 1, "hero": {"id": "1", "name": "R2"}}, "hasNext": True},
        {"incremental": [{"data": {"name": "Artoo"}, "path": ["hero"]}], "hasNext": True},
        {"incremental": [{"data": {"version": 2}, "path": []}], "hasNext": False},
    ]
    expected = [
        ({"version": 1, "hero": {"id": "1", "name": "R2"}}, True),
        ({"version": 1, "hero": {"id": "1", "name": "Artoo"}}, True),
        ({"version": 2, "hero": {"id": "1", "name": "Artoo"}}, False),
    ]
    return run_scenario_all(BOTH, q, payloads, expected)


# ------------------------------------------------------------------ R12


def r12():
    q = (
        "query { hero { id ... @defer(label: \"h\") { name } friends @stream(initialCount: 1, label: \"f\") { name } } "
        "villain { id ... @defer(label: \"v\") { name power } } }"
    )
    payloads = [
        {"data": {"hero": {"id": "1", "friends": [{"name": "Luke"}]}, "villain": {"id": "2"}}, "hasNext": True},
        {
            "incremental": [
                {"data": {"name": "R2-D2"}, "path": ["hero"], "label": "h"},
                {"items": [{"name": "Han"}], "path": ["hero", "friends", 1], "label": "f"},
                {"data": {"name": "Vader"}, "path": ["villain"], "label": "v"},
            ],
            "hasNext": True,
        },
        {
            "incremental": [
                {"items": [{"name": "Leia"}], "path": ["hero", "friends", 2], "label": "f"},
                {"data": {"power": 9}, "path": ["villain"], "label": "v"},
            ],
            "hasNext": False,
        },
    ]
    expected = [
        ({"hero": {"id": "1", "friends": [{"name": "Luke"}]}, "villain": {"id": "2"}}, True),
        (
            {
                "hero": {"id": "1", "friends": [{"name": "Luke"}, {"name": "Han"}], "name": "R2-D2"},
                "villain": {"id": "2", "name": "Vader"},
            },
            True,
        ),
        (
            {
                "hero": {
                    "id": "1",
                    "friends": [{"name": "Luke"}, {"name": "Han"}, {"name": "Leia"}],
                    "name": "R2-D2",
                },
                "villain": {"id": "2", "name": "Vader", "power": 9},
            },
            False,
        ),
    ]
    return run_scenario_all(BOTH, q, payloads, expected)


# ------------------------------------------------------------------ R13


def r13():
    q = "query { hero { name } }"
    body = {"data": {"hero": {"name": "R2-D2"}}}
    fails = []
    for kind in BOTH:
        try:
            if kind == "http":
                snaps = run(kind, q, json_body=body)
                how = "plain application/json response"
            else:
                snaps = run(kind, q, [body])
                how = "single non-incremental payload {data} then complete"
        except Violation as v:
            fails.append(str(v) + " -- for a non-incremental response")
            continue
        label = KIND_LABEL[kind]
        if len(snaps) != 1:
            fails.append(
                f"[{label}] {how}: expected exactly 1 yielded result, got {len(snaps)}"
            )
            continue
        s = snaps[0]
        if s["data"] != body["data"]:
            fails.append(f"[{label}] {how}: .data = {short(s['data'])}; expected {short(body['data'])}")
        if s["has_next"]:
            fails.append(f"[{label}] {how}: .has_next = {s['has_next']!r}; expected False")
        if s["errors"]:
            fails.append(f"[{label}] {how}: .errors = {short(s['error_messages'])}; expected none")
    return fails


# ------------------------------------------------------------------ R14


def r14():
    payloads = [
        {"data": hero(id="1", friends=[]), "hasNext": True},
        {"incremental": [], "hasNext": True},
        {"incremental": [{"data": {"name": "R2-D2"}, "path": ["hero"]}], "hasNext": True},
        {"incremental": [], "hasNext": False},
    ]
    expected = [
        (hero(id="1", friends=[]), True),
        (hero(id="1", friends=[]), True),
        (hero(id="1", friends=[], name="R2-D2"), True),
        (hero(id="1", friends=[], name="R2-D2"), False),
    ]
    return run_scenario_all(BOTH, Q_HERO, payloads, expected)


# ------------------------------------------------------------------ R15


def r15():
    payloads = [
        {"data": hero(id="1", friends=[]), "hasNext": True},
        {"hasNext": True},
        {"incremental": [{"data": {"name": "R2-D2"}, "path": ["hero"]}], "hasNext": True},
        {"hasNext": False},
    ]
    expected = [
        (hero(id="1", friends=[]), True),
        (hero(id="1", friends=[]), True),
        (hero(id="1", friends=[], name="R2-D2"), True),
        (hero(id="1", friends=[], name="R2-D2"), False),
    ]
    return run_scenario_all(BOTH, Q_HERO, payloads, expected)


# ------------------------------------------------------------------ R16 / R17

ERR_PAYLOADS = [
    {
        "data": hero(id="1", name=None, friends=[]),
        "errors": [{"message": "initial boom", "path": ["hero", "name"]}],
        "hasNext": True,
    },
    {
        "incremental": [
            {
                "data": {"bad": None},
                "errors": [{"message": "defer boom", "path": ["hero", "bad"]}],
                "path": ["hero"],
            },
            {"data": {"good": 1}, "path": ["hero"]},
        ],
        "hasNext": True,
    },
    {
        "incremental": [
            {
                "items": [None],
                "errors": [{"message": "stream boom", "path": ["hero", "friends", 0]}],
                "path": ["hero", "friends", 0],
            }
        ],
        "hasNext": True,
    },
    {"incremental": [{"data": {"later": True}, "path": ["hero"]}], "hasNext": False},
]
Q_ERR = "query { hero { id name ... @defer { bad } ... @defer { good } ... @defer { later } friends @stream { name } } }"


def r16():
    fails = []
    for kind in BOTH:
        label = KIND_LABEL[kind]
        try:
            snaps = run(kind, Q_ERR, ERR_PAYLOADS)
        except Violation as v:
            fails.append(str(v) + " -- payloads containing errors must not halt delivery")
            continue
        if len(snaps) != 4:
            fails.append(
                f"[{label}] expected 4 yielded results when payloads 1-3 carry errors, "
                f"got {len(snaps)} (.data: {short([s['data'] for s in snaps])})"
            )
            continue
        h1 = (snaps[0]["data"] or {}).get("hero") if isinstance(snaps[0]["data"], dict) else None
        if not isinstance(h1, dict) or h1.get("id") != "1":
            fails.append(f"[{label}] result #1 (data + errors) .data = {short(snaps[0]['data'])}; expected the initial data with hero.id '1'")
        h2 = (snaps[1]["data"] or {}).get("hero") if isinstance(snaps[1]["data"], dict) else None
        if not isinstance(h2, dict) or h2.get("good") != 1:
            fails.append(f"[{label}] result #2: the item after an errored incremental item was not merged; .data = {short(snaps[1]['data'])}; expected hero.good == 1")
        h4 = (snaps[3]["data"] or {}).get("hero") if isinstance(snaps[3]["data"], dict) else None
        if not isinstance(h4, dict) or h4.get("good") != 1 or h4.get("later") is not True:
            fails.append(f"[{label}] result #4: payload after errored payloads not merged; .data = {short(snaps[3]['data'])}; expected hero.good == 1 and hero.later == true")
        if [bool(s["has_next"]) for s in snaps] != [True, True, True, False]:
            fails.append(f"[{label}] .has_next sequence {[s['has_next'] for s in snaps]!r}; expected [True, True, True, False]")
    return fails


def r17():
    fails = []
    want = {0: "initial boom", 1: "defer boom", 2: "stream boom"}
    for kind in BOTH:
        label = KIND_LABEL[kind]
        try:
            snaps = run(kind, Q_ERR, ERR_PAYLOADS)
        except Violation as v:
            fails.append(str(v))
            continue
        if len(snaps) < 3:
            fails.append(f"[{label}] only {len(snaps)} result(s) yielded; cannot see per-payload errors")
            continue
        for i, msg in want.items():
            got = snaps[i]["error_messages"]
            if not any(msg in m for m in got):
                fails.append(
                    f"[{label}] result #{i + 1} .errors = {short(got)}; expected it to "
                    f"include the error {msg!r} carried by payload #{i + 1}"
                )
    return fails


SCEN = {
    "R1": r1, "R2": r2, "R3": r3, "R4": r4, "R5": r5, "R6": r6, "R8": r8,
    "R9": r9, "R10": r10, "R11": r11, "R12": r12, "R13": r13, "R14": r14,
    "R15": r15, "R16": r16, "R17": r17,
}

if __name__ == "__main__":
    main_guard(SCEN[sys.argv[1]])
