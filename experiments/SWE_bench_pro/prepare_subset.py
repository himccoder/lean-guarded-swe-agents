"""Build the fixed SWE-Bench-Pro Python subset used for the guarding experiments.

Scope (decided 2026-11-14):
  * Python repos runnable on an Apple-Silicon laptop under amd64 emulation:
    ansible/ansible and internetarchive/openlibrary.
  * qutebrowser/qutebrowser is EXCLUDED: its Qt/Chromium tests crash the
    pytest process under emulation (XIO fatal error), so it cannot be scored.
    The exclusion is applied identically to every experimental arm.
  * 25 instances per repo, sampled with a fixed seed so every arm
    (baseline, guarded, ablations) runs on exactly the same instances.

The agent-facing `problem_statement` is the official V2 `instruction.md` verbatim
(problem statement + requirements + interface + constraints). The original
statement is kept in `problem_statement_raw`.

Usage:
  .venv/bin/python experiments/SWE_bench_pro/prepare_subset.py
"""
import argparse
import json
import random
from pathlib import Path

from datasets import load_dataset

REPOS = ["ansible/ansible", "internetarchive/openlibrary"]
REPO_ROOT = Path(__file__).resolve().parents[2]


V2_INSTR_URL = "https://raw.githubusercontent.com/scaleapi/SWE-bench_Pro-os/main/v2/tasks/{iid}/instruction.md"
V2_CACHE = REPO_ROOT / "data" / "SWE_bench_pro_v2_tasks"


def official_instruction(iid: str) -> str:
    """The exact text the official V2 harness shows the agent (v2/tasks/<id>/instruction.md), cached."""
    import urllib.request
    f = V2_CACHE / iid / "instruction.md"
    if not f.exists() or f.stat().st_size == 0:
        f.parent.mkdir(parents=True, exist_ok=True)
        with urllib.request.urlopen(V2_INSTR_URL.format(iid=iid), timeout=60) as r:
            f.write_bytes(r.read())
    return f.read_text()


def build_task_text(row: dict) -> str:
    parts = [row["problem_statement"].strip()]
    if (row.get("requirements") or "").strip():
        parts.append("Requirements:\n" + row["requirements"].strip())
    if (row.get("interface") or "").strip():
        parts.append("New interfaces introduced:\n" + row["interface"].strip())
    return "\n\n".join(parts)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--per-repo", type=int, default=25)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--out", default=str(REPO_ROOT / "data" / "SWE_bench_pro_python50"))
    ap.add_argument("--complement-of", help="instance_ids.json of an existing subset: select ALL "
                    "instances of REPOS not in it (used for hard-subset screening)")
    ap.add_argument("--random-all", type=int, metavar="N", help="sample N instances uniformly from the "
                    "WHOLE public set (all repos/languages) -- the standard random subset")
    args = ap.parse_args()

    ds = load_dataset("ScaleAI/SWE-bench_Pro", split="test")
    print(f"Full SWE-Bench-Pro public test set: {len(ds)} instances")

    rng = random.Random(args.seed)
    chosen = []
    exclude = set(json.loads(Path(args.complement_of).read_text())) if args.complement_of else set()
    if args.random_all:
        chosen = sorted(rng.sample(sorted(ds["instance_id"]), args.random_all))
    for repo in ([] if args.random_all else REPOS):
        ids = sorted(r["instance_id"] for r in ds if r["repo"] == repo)
        if args.complement_of:
            pick = [i for i in ids if i not in exclude]
        else:
            pick = sorted(rng.sample(ids, args.per_repo))
        print(f"{repo}: {len(ids)} available, selected {len(pick)}")
        chosen.extend(pick)
    chosen_set = set(chosen)

    sub = ds.filter(lambda r: r["instance_id"] in chosen_set)
    # agent-facing text = the official V2 instruction.md verbatim (PR description + requirements +
    # interfaces + the "do not look up existing solutions" constraint)
    sub = sub.map(lambda r: {"problem_statement_raw": r["problem_statement"],
                             "problem_statement": official_instruction(r["instance_id"])})
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    sub.to_parquet(str(out / "test.parquet"))
    (out / "instance_ids.json").write_text(json.dumps(sorted(chosen), indent=2))
    print(f"Wrote {len(sub)} instances to {out}")


if __name__ == "__main__":
    main()
