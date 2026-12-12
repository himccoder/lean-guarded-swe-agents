"""Export per-task numbers for DeepSWE Pier job directories to CSV (one row per trial).

Columns: task, language (official label from task.toml), reward, F2P/P2P passed/total,
steps, cost, minutes, token totals summed over model calls (input, cached input, output,
reasoning), peak context (largest prompt of any call), patch size, and exception.

Usage (from the repo root):
  python3 -I experiments/DeepSWE/results/export_run_tables.py tmp/runs/deepswe/<job> [...] \
      --out-dir experiments/DeepSWE/results
Writes <out-dir>/<job>_per_task.csv for each job.
"""

import argparse
import csv
import json
import pathlib
import re
import sys

REPO = pathlib.Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO / "experiments/DeepSWE"))
from summarize import load_trials  # noqa: E402

TASKS = REPO / "data/deep-swe/tasks"


def language(task: str) -> str:
    toml = TASKS / task / "task.toml"
    if toml.exists():
        m = re.search(r'^\s*language\s*=\s*"([^"]+)"', toml.read_text(), re.M)
        if m:
            return m.group(1)
    return ""


def token_stats(trial_dir: pathlib.Path) -> dict:
    out = dict(input_tokens="", cached_input_tokens="", output_tokens="", reasoning_tokens="",
               peak_context_tokens="", model_calls="")
    tp = trial_dir / "agent/trajectory.json"
    if not tp.exists():
        return out
    steps = json.loads(tp.read_text()).get("steps") or []
    p = c = k = r = mx = n = 0
    for s in steps:
        m = s.get("metrics") or {}
        if "prompt_tokens" not in m:
            continue
        n += 1
        p += m.get("prompt_tokens") or 0
        c += m.get("completion_tokens") or 0
        k += m.get("cached_tokens") or 0
        r += ((m.get("extra") or {}).get("completion_tokens_details") or {}).get("reasoning_tokens") or 0
        mx = max(mx, m.get("prompt_tokens") or 0)
    if n:
        out.update(input_tokens=p, cached_input_tokens=k, output_tokens=c, reasoning_tokens=r,
                   peak_context_tokens=mx, model_calls=n)
    return out


def patch_stats(trial_dir: pathlib.Path) -> dict:
    pp = trial_dir / "artifacts/model.patch"
    if not pp.exists():
        return dict(patch_files="", patch_added="", patch_removed="")
    lines = pp.read_text(errors="replace").splitlines()
    return dict(
        patch_files=sum(1 for l in lines if l.startswith("diff --git")),
        patch_added=sum(1 for l in lines if l.startswith("+") and not l.startswith("+++")),
        patch_removed=sum(1 for l in lines if l.startswith("-") and not l.startswith("---")),
    )


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("jobs", nargs="+", type=pathlib.Path)
    ap.add_argument("--out-dir", type=pathlib.Path, default=pathlib.Path("experiments/DeepSWE/results"))
    a = ap.parse_args()
    a.out_dir.mkdir(parents=True, exist_ok=True)
    for job in a.jobs:
        rows = []
        for t in load_trials(job):
            d = job / t["trial"]
            f2p_p, f2p_t = (t["f2p"].split("/") + ["", ""])[:2]
            p2p_p, p2p_t = (t["p2p"].split("/") + ["", ""])[:2]
            rows.append(dict(
                job=t["job"], trial=t["trial"], task=t["task"], language=language(t["task"]),
                agent=t["agent"], model=t["model"], reward=t["reward"],
                f2p_passed=f2p_p, f2p_total=f2p_t, p2p_passed=p2p_p, p2p_total=p2p_t,
                steps=t["steps"], cost_usd=t["cost"],
                agent_min=round(t["agent_min"], 2) if t["agent_min"] is not None else "",
                total_min=round(t["total_min"], 2) if t["total_min"] is not None else "",
                **token_stats(d), **patch_stats(d),
                exception=t["exception"] or "",
            ))
        rows.sort(key=lambda r: r["task"])
        out = a.out_dir / f"{job.name}_per_task.csv"
        with out.open("w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
            w.writeheader()
            w.writerows(rows)
        print(f"{out}: {len(rows)} rows")


if __name__ == "__main__":
    main()
