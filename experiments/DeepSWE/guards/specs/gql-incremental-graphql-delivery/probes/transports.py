"""Transport-level probes for incremental delivery.

Usage: python transports.py <RID>
"""

import json
import sys

from incr_lib import KIND_LABEL, Violation, expect_sequence, main_guard, run, short

Q = """
query HeroQuery {
  hero {
    id
    ... @defer { name }
    friends @stream(initialCount: 1) { name ... @defer { id } }
  }
}
"""

# A realistic stream: initial payload, a deferred fragment, a stream item, an
# empty incremental array, a nested defer through a list index, a hasNext-only end.
COMBO = [
    {"data": {"hero": {"id": "1", "friends": [{"name": "Luke"}]}}, "hasNext": True, "extensions": {"n": 1}},
    {"incremental": [{"data": {"name": "R2-D2"}, "path": ["hero"]}], "hasNext": True},
    {"incremental": [{"items": [{"name": "Han"}], "path": ["hero", "friends", 1]}], "hasNext": True, "extensions": {"n": 3}},
    {"incremental": [], "hasNext": True},
    {"incremental": [{"data": {"id": "1002"}, "path": ["hero", "friends", 1]}], "hasNext": True},
    {"hasNext": False},
]
S1 = {"hero": {"id": "1", "friends": [{"name": "Luke"}]}}
S2 = {"hero": {"id": "1", "friends": [{"name": "Luke"}], "name": "R2-D2"}}
S3 = {"hero": {"id": "1", "friends": [{"name": "Luke"}, {"name": "Han"}], "name": "R2-D2"}}
S5 = {"hero": {"id": "1", "friends": [{"name": "Luke"}, {"name": "Han", "id": "1002"}], "name": "R2-D2"}}
COMBO_EXPECTED = [(S1, True), (S2, True), (S3, True), (S3, True), (S5, True), (S5, False)]
COMBO_EXT = [{"n": 1}, None, {"n": 3}, None, None, None]


def combo(kind):
    try:
        snaps = run(kind, Q, COMBO)
    except Violation as v:
        return [str(v)]
    fails = expect_sequence(kind, snaps, COMBO_EXPECTED)
    if len(snaps) == len(COMBO_EXT):
        got = [s["extensions"] for s in snaps]
        if any((g != w) if w is not None else bool(g) for g, w in zip(got, COMBO_EXT)):
            fails.append(
                f"[{KIND_LABEL[kind]}] .extensions per result = {short(got)}; expected {short(COMBO_EXT)}"
            )
    return fails


def r18():
    record = {}
    payloads = COMBO[:3] + [{"hasNext": False}]
    try:
        snaps = run("http", Q, payloads, record=record)
    except Violation as v:
        return [str(v)]
    fails = expect_sequence("http", snaps, [(S1, True), (S2, True), (S3, True), (S3, False)])
    body = record.get("body")
    try:
        sent = json.loads(body) if body else None
    except ValueError:
        sent = None
    if not isinstance(sent, dict) or "@defer" not in str(sent.get("query", "")):
        fails.append(
            f"[{KIND_LABEL['http']}] the POST body should be the usual JSON GraphQL "
            f"request carrying the query (with its @defer/@stream); got {short(body, 160)}"
        )
    return fails


def r19():
    record = {}
    payloads = COMBO[:2] + [{"hasNext": False}]
    try:
        run("http", Q, payloads, record=record)
    except Violation as v:
        if "headers" not in record:
            return [str(v) + " -- no request reached the server"]
    headers = {k.lower(): v for k, v in (record.get("headers") or {}).items()}
    accept = headers.get("accept", "")
    if "multipart/mixed" not in accept or "deferSpec=20220824" not in accept:
        return [
            "execute_incremental over AIOHTTPTransport sent Accept: "
            f"{accept!r}; expected it to advertise incremental delivery, i.e. contain "
            "'multipart/mixed' and 'deferSpec=20220824'"
        ]
    return []


def r20():
    return combo("ws")


def r21():
    return combo("ws_apollo")


def r22():
    return combo("aiohttp_ws")


SCEN = {"R18": r18, "R19": r19, "R20": r20, "R21": r21, "R22": r22}

if __name__ == "__main__":
    main_guard(SCEN[sys.argv[1]])
