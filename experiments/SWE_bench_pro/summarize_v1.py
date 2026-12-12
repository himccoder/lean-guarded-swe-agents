"""Combined V1 report over batches: overall, on gold-valid tasks, and vs the V2 baseline where available."""
import glob, json, sys, math
import pandas as pd
v2 = {}
for f in glob.glob("tmp/runs/pro_v2_full_baseline/_batches/eval_batch*.json"):
    v2.update(json.load(open(f))["results"])
v2ids = set(pd.read_parquet("data/SWE_bench_pro_v2_full/test.parquet").instance_id)
def wilson(k, n, z=1.96):
    if n == 0: return (0, 0)
    p = k / n; d = 1 + z * z / n; c = (p + z * z / (2 * n)) / d; h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (c - h, c + h)
rows = []
for out in sys.argv[1:]:
    a = json.load(open(f"{out}/eval_v1.json"))["results"]; g = json.load(open(f"{out}/selftest_gold.json"))["results"]
    for i, v in a.items():
        rows.append(dict(batch=out.split("/")[-1], iid=i, resolved=v["resolved"], status=v["status"], gold_ok=g[i]["resolved"],
                         in_v2=i in v2ids, v2_res=v2.get(i, {}).get("resolved"), f2p_fail=len(v.get("f2p_failed", [])),
                         n_f2p=v.get("n_f2p"), p2p_fail=len(v.get("p2p_failed", []))))
df = pd.DataFrame(rows)
def line(name, d):
    k, n = int(d.resolved.sum()), len(d); lo, hi = wilson(k, n)
    return f"{name:45s} {k:3d}/{n:<3d} = {k/max(1,n):6.1%}   95% CI {lo:.0%}-{hi:.0%}"
print(line("V1, all tasks (official-style score)", df))
print(line("V1, tasks whose gold patch passes here", df[df.gold_ok]))
b = df[df.v2_res.notna()]
print(line("V1, tasks also graded in our V2 run", b)); print(line("   same tasks under V2 (baseline run)", b.assign(resolved=b.v2_res.astype(bool))))
print(f"tasks dropped in V2: {(~df.in_v2).sum()}   gold fails here: {(~df.gold_ok).sum()}")
for _, r in df.sort_values(["batch", "iid"]).iterrows():
    print(f"  {'OK' if r.resolved else 'XX'} {r.batch[-6:]} {r.iid[:72]:72s} {r.status:9s} gold={'ok' if r.gold_ok else 'FAIL'} "
          f"v2={'-' if r.v2_res is None or r.v2_res!=r.v2_res else ('ok' if r.v2_res else 'XX')} f2p_fail={r.f2p_fail}/{r.n_f2p} p2p_fail={r.p2p_fail}")
