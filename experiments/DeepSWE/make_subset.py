"""Build a seeded, language-stratified random subset of DeepSWE v1.1 tasks.

Quotas follow each language's share of the full 113-task corpus (largest-remainder
rounding), so the subset has the same language mix as the leaderboard runs.

Usage:
  .venv-pier/bin/python -I experiments/DeepSWE/make_subset.py \
      --tasks data/deep-swe/tasks --n 24 --seed 0 \
      --out experiments/DeepSWE/subsets/dev24.txt [--exclude other.txt ...]
"""

import argparse
import collections
import math
import pathlib
import random
import tomllib


def load_tasks(root: pathlib.Path) -> dict[str, str]:
    """Map task dir name -> language."""
    tasks = {}
    for d in sorted(root.iterdir()):
        toml_path = d / "task.toml"
        if not toml_path.is_file():
            continue
        meta = tomllib.loads(toml_path.read_text()).get("metadata", {})
        tasks[d.name] = meta["language"]
    return tasks


def quotas(counts: dict[str, int], n: int) -> dict[str, int]:
    total = sum(counts.values())
    raw = {lang: n * c / total for lang, c in counts.items()}
    q = {lang: math.floor(x) for lang, x in raw.items()}
    leftover = n - sum(q.values())
    # Largest remainder; ties broken by language name for determinism.
    for lang in sorted(raw, key=lambda l: (-(raw[l] - q[l]), l))[:leftover]:
        q[lang] += 1
    return q


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--tasks", type=pathlib.Path, required=True)
    ap.add_argument("--n", type=int, default=24)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--out", type=pathlib.Path, required=True)
    ap.add_argument("--exclude", type=pathlib.Path, nargs="*", default=[])
    args = ap.parse_args()

    tasks = load_tasks(args.tasks)
    excluded = set()
    for f in args.exclude:
        excluded |= {l.strip() for l in f.read_text().splitlines() if l.strip()}

    by_lang = collections.defaultdict(list)
    for name, lang in tasks.items():
        if name not in excluded:
            by_lang[lang].append(name)

    q = quotas({lang: sum(1 for l in tasks.values() if l == lang) for lang in by_lang}, args.n)
    rng = random.Random(args.seed)
    picked = []
    for lang in sorted(by_lang):
        pool = sorted(by_lang[lang])
        k = min(q[lang], len(pool))
        picked += [(lang, t) for t in rng.sample(pool, k)]

    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text("".join(f"{t}\n" for _, t in sorted(picked, key=lambda x: x[1])))
    print(f"wrote {len(picked)} tasks to {args.out}")
    print("quota:", dict(sorted(q.items())))
    for lang, t in sorted(picked):
        print(f"  {lang:11s} {t}")


if __name__ == "__main__":
    main()
