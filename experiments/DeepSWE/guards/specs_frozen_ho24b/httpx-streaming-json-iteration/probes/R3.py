from lib import *
need_api()
txt = '["é€", {"k": "x"}]'
exp = ["é€", {"k": "x"}]
encs = {"utf-8": txt.encode("utf-8"), "utf-8-sig(BOM)": txt.encode("utf-8-sig"),
        "utf-16(BOM)": txt.encode("utf-16"), "utf-16-le": txt.encode("utf-16-le"), "utf-16-be": txt.encode("utf-16-be"),
        "utf-32(BOM)": txt.encode("utf-32"), "utf-32-le": txt.encode("utf-32-le"), "utf-32-be": txt.encode("utf-32-be")}
for name, body in encs.items():
    expect_values(body, "application/json", exp, label=f"no charset, {name}: ")
# same detection for ndjson / json-seq payloads
nd = '{"a": "é"}\n2\n'
for name in ["utf-16(BOM)", "utf-16-le", "utf-32-be", "utf-8-sig(BOM)"]:
    py = {"utf-16(BOM)": "utf-16", "utf-16-le": "utf-16-le", "utf-32-be": "utf-32-be", "utf-8-sig(BOM)": "utf-8-sig"}[name]
    expect_values(nd.encode(py), "application/ndjson", [{"a": "é"}, 2], label=f"ndjson no charset, {name}: ")
    expect_values(('\x1e' + '{"a": "é"}\n\x1e2\n').encode(py), "application/json-seq", [{"a": "é"}, 2], label=f"json-seq no charset, {name}: ")
finish()
