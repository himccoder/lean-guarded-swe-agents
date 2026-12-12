"""Build a SWE-bench Pro V1 subset for our runner: V1 statement/requirements/interface in the same
instruction wrapper as V2's instruction.md, V1 image (jefzda/sweap-images:<dockerhub_tag>), version 1.0.
  .venv/bin/python experiments/SWE_bench_pro/prepare_v1_subset.py --n 24 --seed 1 --exclude data/SWE_bench_pro_v1_dev24 --out data/SWE_bench_pro_v1_b2
  (or --ids-from <dir with instance_ids.json> to take a fixed id list)"""
import argparse, json, random
from pathlib import Path
import pandas as pd

HEAD = ("A code repository is available in the `/app` directory. Your task is to implement the changes "
        "necessary to satisfy the following Pull Request (PR) description:\n\n<pr_description>\n")
TAIL = ("\n</pr_description>\n\nConstraints:\n* Do not reference, look up, or copy existing solutions, external PRs, "
        "or online workarounds. The implementation must be entirely your own independent work.\n")

ap = argparse.ArgumentParser()
ap.add_argument("--v1", default="data/SWE_bench_pro_v1_full/test.parquet")
ap.add_argument("--n", type=int); ap.add_argument("--seed", type=int, default=0)
ap.add_argument("--exclude", nargs="*", default=[]); ap.add_argument("--ids-from")
ap.add_argument("--out", required=True)
a = ap.parse_args()
v1 = pd.read_parquet(a.v1)
if a.ids_from:
    ids = json.load(open(Path(a.ids_from) / "instance_ids.json"))
else:
    ex = set()
    for d in a.exclude:
        ex |= set(json.load(open(Path(d) / "instance_ids.json")))
    pool = sorted(set(v1.instance_id) - ex)
    ids = random.Random(a.seed).sample(pool, a.n)
s = v1.set_index("instance_id").loc[ids].reset_index()
s["problem_statement_raw"] = s.problem_statement
s["problem_statement"] = [HEAD + p.strip() + "\n\n## Requirements\n\n" + r.strip() + "\n\n## New Interfaces\n\n"
                          + (f.strip() or "No new interfaces are introduced.") + TAIL
                          for p, r, f in zip(s.problem_statement, s.requirements, s.interface)]
s["docker_image"] = ["jefzda/sweap-images:" + t for t in s.dockerhub_tag]
s["version"] = "1.0"
out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
s.to_parquet(out / "test.parquet", index=False)
json.dump(sorted(ids), open(out / "instance_ids.json", "w"), indent=1)
v2 = set(pd.read_parquet("data/SWE_bench_pro_v2_full/test.parquet").instance_id)
print(f"{len(s)} tasks -> {out}; repos {s.repo.value_counts().to_dict()}; in V2: {sum(i in v2 for i in ids)}, dropped in V2: {sum(i not in v2 for i in ids)}")
