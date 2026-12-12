"""Merge batch results of a full run and print the headline + breakdowns.

Usage: .venv/bin/python experiments/SWE_bench_pro/summarize.py <run_dir> <dataset_dir>
Writes <run_dir>/eval_results.json (merged) and <run_dir>/summary.json.
"""
import collections
import glob
import json
import re
import subprocess
import sys
from pathlib import Path

import pandas as pd


def main(run_dir, data_dir):
    run, d = Path(run_dir), pd.read_parquet(Path(data_dir) / "test.parquet").set_index("instance_id")
    res = {}
    for f in sorted(glob.glob(str(run / "_batches" / "eval_batch*.json"))):
        res.update(json.load(open(f))["results"])
    n = sum(v["resolved"] for v in res.values())
    hard = set((Path(__file__).resolve().parents[2] / "data/SWE_bench_pro_v2_tasks/hard51_ids.txt").read_text().split())

    def table(key):
        g = collections.defaultdict(lambda: [0, 0])
        for i, v in res.items():
            g[key(i)][0] += v["resolved"]; g[key(i)][1] += 1
        return {k: f"{a}/{b} ({a / b:.0%})" for k, (a, b) in sorted(g.items(), key=lambda x: -x[1][1])}

    cost = sum(float(x) for x in re.findall(r"cost=\$([0-9.]+)", (run / "_batches" / "run.log").read_text(errors="replace"))) \
        if (run / "_batches" / "run.log").exists() else None
    summ = {
        "graded": len(res), "of": len(d), "resolved": n, "resolve_rate": round(n / max(1, len(res)), 4),
        "by_language": table(lambda i: d.loc[i, "repo_language"]),
        "by_repo": table(lambda i: d.loc[i, "repo"]),
        "hard51": table(lambda i: "HARD-51" if i in hard else "rest"),
        "by_status": dict(collections.Counter(v["status"] for v in res.values())),
        "budget_expired": len(glob.glob(str(run / "*.budget_expired"))),
        "agent_cost_usd": round(cost, 2) if cost is not None else None,
    }
    json.dump({"summary": summ, "results": res}, open(run / "eval_results.json", "w"), indent=2)
    json.dump(summ, open(run / "summary.json", "w"), indent=2)
    print(json.dumps(summ, indent=2))
    here = Path(__file__).resolve().parent
    for chk in ("check_network.py", "check_history.py"):
        out = subprocess.run([sys.executable, str(here / chk), str(run)], capture_output=True, text=True).stdout
        print(f"--- {chk}:", out.strip().splitlines()[-1] if out.strip() else "(no output)")


if __name__ == "__main__":
    main(*sys.argv[1:3])
