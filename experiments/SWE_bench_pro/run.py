"""SWE-Bench-Pro runner: reuses the SWE-bench-Verified pipeline unchanged
(threading, watchdogs, resume, predictions.jsonl) and swaps in only the
Pro-specific container client and per-instance runner.

Example (baseline, unguarded passed_workflow_1):
  # API key is read from <repo>/.env automatically (DEEPSEEK_API_KEY)
  .venv/bin/python experiments/SWE_bench_pro/run.py \
    --workflow-file experiments/SWE_bench_pro/passed_workflow_1.yaml \
    --model deepseek/deepseek-flash \
    --dataset data/SWE_bench_pro_python50 --split test --no-exclude \
    --max-parallel 4 --save-logs --output-dir tmp/runs/pro_baseline_seed1

Then score with:
  .venv/bin/python experiments/SWE_bench_pro/evaluate.py --predictions tmp/runs/pro_baseline_seed1/predictions.jsonl
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import SWE_bench_verified.run as base  # noqa: E402
from SWE_bench_pro import pro_data  # noqa: E402
from SWE_bench_pro.docker_client import ProDockerExecClient  # noqa: E402
from SWE_bench_pro.instance import run_pro_instance  # noqa: E402

if __name__ == "__main__":
    import os
    from dotenv import load_dotenv
    load_dotenv(pro_data.REPO_ROOT / ".env")  # API keys (tolerates `KEY = value` formatting)
    if "--model" in sys.argv:
        os.environ.setdefault("MODEL_NAME", sys.argv[sys.argv.index("--model") + 1])  # workflow uses ${MODEL_NAME}
    if "--dataset" in sys.argv:
        pro_data.load_rows(Path(sys.argv[sys.argv.index("--dataset") + 1]))
    base.DockerExecClient = ProDockerExecClient
    base.run_instance = run_pro_instance
    base.main()
