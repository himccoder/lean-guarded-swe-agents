"""Score SWE-Bench-Pro V2 predictions locally with the OFFICIAL V2 verifier, following
the official patch-replay protocol (scaleapi/SWE-bench_Pro-os, v2/tooling/patch_replay.py):

  fresh container from the pristine task image (the agent's sandbox is discarded)
  cd /app; git apply --verbose patch || git apply --3way patch || patch --fuzz=3 -p1 -i patch
  bash /tests/test.sh      # unchanged v2/tasks/<id>/tests/test.sh: resets test code + fixtures to
                           # base, applies the hidden test patch, runs run_script.sh + parser.py,
                           # resolved <=> (FAIL_TO_PASS | PASS_TO_PASS) subset of PASSED
  reward = /logs/verifier/reward.txt

Usage:
  .venv/bin/python experiments/SWE_bench_pro/evaluate.py --predictions <run>/predictions.jsonl --dataset <dir>
  .venv/bin/python experiments/SWE_bench_pro/evaluate.py --gold --instance-ids <id> ...   # harness self-test
"""
import argparse
import json
import shutil
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from SWE_bench_pro import pro_data  # noqa: E402

ENTRY = """cd /app 2>/dev/null || cd /testbed
if [ -s /workspace/replay.patch ]; then
  git apply --verbose /workspace/replay.patch > /workspace/apply.log 2>&1 \\
    || git apply --3way /workspace/replay.patch >> /workspace/apply.log 2>&1 \\
    || patch --fuzz=3 -p1 -i /workspace/replay.patch >> /workspace/apply.log 2>&1 \\
    || echo APPLY_FAILED > /workspace/apply_status
fi
bash /tests/test.sh > /workspace/verifier.log 2>&1
echo DONE > /workspace/status
"""


def strip_binary_hunks(patch: str) -> str:
    out, skip = [], False
    for chunk in patch.split("diff --git ")[1:]:
        skip = "GIT binary patch" in chunk or "Binary files" in chunk
        if not skip:
            out.append("diff --git " + chunk)
    return "".join(out) if out else patch


def eval_one(iid: str, patch: str, ws_root: Path, timeout: int) -> dict:
    r = pro_data.row(iid)
    ws = ws_root / iid
    if ws.exists():
        shutil.rmtree(ws)
    (ws / "logs").mkdir(parents=True)
    tests = pro_data.v2_tests_dir(iid)
    (ws / "replay.patch").write_text(strip_binary_hunks(patch) if patch.strip() else "")
    (ws / "entryscript.sh").write_text(ENTRY)

    t0 = time.time()
    res = {"instance_id": iid, "resolved": False, "status": "ERROR"}
    try:
        subprocess.run(
            ["docker", "run", "--rm", "--platform", "linux/amd64",
             "-v", f"{ws.resolve()}:/workspace", "-v", f"{tests.resolve()}:/tests:ro",
             "-v", f"{(ws / 'logs').resolve()}:/logs/verifier",
             "--entrypoint", "/bin/bash", r["docker_image"], "-c", "bash /workspace/entryscript.sh"],
            capture_output=True, text=True, timeout=timeout,
        )
    except subprocess.TimeoutExpired:
        res["status"] = "TIMEOUT"
        return res
    res["eval_seconds"] = round(time.time() - t0, 1)
    if not (ws / "status").exists():
        res["status"] = "NO_STATUS"
        return res
    res["status"] = "APPLY_FAILED" if (ws / "apply_status").exists() else "DONE"
    reward = (ws / "logs" / "reward.txt").read_text().strip() if (ws / "logs" / "reward.txt").exists() else ""
    res["resolved"] = reward == "1"
    # diagnostics (the reward above is the official verdict)
    cfg = json.loads((tests / "config.json").read_text())
    f2p, p2p = set(pro_data.parse_test_list(cfg.get("fail_to_pass"))), set(pro_data.parse_test_list(cfg.get("pass_to_pass")))
    out_f = ws / "logs" / "output.json"
    passed = {t.get("name") for t in json.loads(out_f.read_text()).get("tests", []) if t.get("status") == "PASSED"} \
        if out_f.exists() else set()
    res.update(f2p_failed=sorted(f2p - passed), p2p_failed=sorted(p2p - passed), n_f2p=len(f2p), n_p2p=len(p2p))
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--predictions", help="predictions.jsonl from run.py")
    ap.add_argument("--gold", action="store_true", help="score the gold patch (harness self-test)")
    ap.add_argument("--instance-ids", nargs="+")
    ap.add_argument("--dataset", default=str(pro_data.DEFAULT_DATASET))
    ap.add_argument("--max-workers", type=int, default=3)
    ap.add_argument("--timeout", type=int, default=1800)
    ap.add_argument("--out", help="results json (default: next to predictions)")
    args = ap.parse_args()

    rows = pro_data.load_rows(Path(args.dataset))
    if args.gold:
        ids = args.instance_ids or sorted(rows)
        preds = {i: rows[i]["patch"] for i in ids}
        out_path = Path(args.out or "tmp/eval/gold_results.json")
    else:
        preds = {}
        for line in Path(args.predictions).read_text().splitlines():
            if line.strip():
                p = json.loads(line)
                preds[p["instance_id"]] = p.get("model_patch") or ""
        ids = args.instance_ids or sorted(rows)  # instances with no prediction count as unresolved
        for iid in ids:  # fallback: patch saved on disk (e.g. captured when the 50-min budget expired)
            f = Path(args.predictions).parent / f"{iid}.diff"
            if not (preds.get(iid) or "").strip() and f.exists():
                preds[iid] = f.read_text()
        out_path = Path(args.out or Path(args.predictions).with_name("eval_results.json"))
    ws_root = out_path.parent / (out_path.stem + "_workspaces")

    results = {}
    with ThreadPoolExecutor(max_workers=args.max_workers) as ex:
        futs = {}
        for iid in ids:
            patch = preds.get(iid, "")
            if not patch.strip():
                results[iid] = {"instance_id": iid, "resolved": False, "status": "NO_PATCH"}
                continue
            futs[ex.submit(eval_one, iid, patch, ws_root, args.timeout)] = iid
        for f in as_completed(futs):
            r = f.result()
            results[r["instance_id"]] = r
            print(f"[{'RESOLVED' if r['resolved'] else 'unresolved'}] {r['instance_id'][:70]} ({r['status']})", flush=True)

    n_res = sum(r["resolved"] for r in results.values())
    summary = {"total": len(ids), "resolved": n_res, "resolve_rate": round(n_res / max(1, len(ids)), 4),
               "by_status": {s: sum(r["status"] == s for r in results.values()) for s in {r["status"] for r in results.values()}}}
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps({"summary": summary, "results": results}, indent=2))
    print(json.dumps(summary, indent=2))
    print(f"Wrote {out_path}")


if __name__ == "__main__":
    main()
