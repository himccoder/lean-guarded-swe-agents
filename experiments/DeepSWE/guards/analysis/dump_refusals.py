"""Dump the 20 guard refusals (ho24 v1, ho24b v2): blocking reasons, the requirement text and pins, probe output."""
import json, pathlib, sys
ROOT = pathlib.Path(".").resolve()
G = ROOT / "experiments/DeepSWE/guards"
out = []
for job in sorted((ROOT / "tmp/runs/deepswe").glob("ho24*_dsflash_guard_b*")):
    if not job.is_dir(): continue
    st = "ho24b" if job.name.startswith("ho24b") else "ho24"
    for tr in sorted(job.iterdir()):
        ev = tr / "agent/guard_events.jsonl"
        if not ev.exists(): continue
        evs = [json.loads(l) for l in ev.read_text().splitlines() if l.strip()]
        ref = [e for e in evs if e.get("event") == "refused"]
        if not ref: continue
        e = ref[0]; pre = tr.name.rsplit("__", 1)[0]
        task = next(d.name for d in (G / f"specs_frozen_{st}").iterdir() if d.name.startswith(pre))
        spec = json.loads((G / f"specs_frozen_{st}" / task / "spec.json").read_text())
        reqs = {r["id"]: r for r in spec["requirements"]}
        lo = e.get("lean_output") or []
        reasons = [l.split()[1] for l in lo if l.startswith("REASON ")]
        regs = [l[len("REGRESSION "):] for l in lo if l.startswith("REGRESSION ")]
        tails = e.get("probe_tails") or {}
        if isinstance(tails, str):
            import ast
            try: tails = ast.literal_eval(tails)
            except Exception: tails = {"_raw": tails}
        out.append({"set": st, "job": job.name, "task": task, "trial": tr.name, "reasons": reasons, "regressions": regs,
                    "reqs": {rid: {k: reqs[rid].get(k) for k in ("kind", "category", "quote", "statement", "pinned", "interpretations", "source_lines")} for rid in reasons if rid in reqs},
                    "tails": {rid: tails.get(rid) for rid in reasons}, "gate": e.get("gate_version")})
json.dump(out, open("tmp/guard_eval/quoted_pin/refusals.json", "w"), indent=1)
print(len(out), "refusals")
for r in out: print(r["set"], r["task"], r["reasons"], len(r["regressions"]), "regs")
