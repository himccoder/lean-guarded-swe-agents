"""Score SWE-Bench-Pro **V1** predictions locally, replicating the official V1 harness
(scaleapi/SWE-bench_Pro-os, swe_bench_pro_eval.py, --use_local_docker):

  fresh container from the V1 image  jefzda/sweap-images:<dockerhub_tag>
  export <ENV lines of base + instance Dockerfile>
  cd /app; git reset --hard <base>; git checkout <base>; git apply -v patch.diff
  <last line of before_repo_set_cmd>      # checks the hidden test files out of the fix commit
  bash run_script.sh <selected_test_files_to_run joined by ','>; python parser.py ... output.json
  resolved <=> (FAIL_TO_PASS | PASS_TO_PASS) subset of PASSED tests     (V1 field values)

Only deviation: `--network none` during grading by default (official default has network; use
--network bridge for Go images that download modules at test time, e.g. some vuls tasks).

Usage:
  .venv/bin/python experiments/SWE_bench_pro/evaluate_v1.py --predictions <run>/predictions.jsonl --dataset data/SWE_bench_pro_v1_dev24
  .venv/bin/python experiments/SWE_bench_pro/evaluate_v1.py --gold --dataset data/SWE_bench_pro_v1_dev24   # harness self-test
  .venv/bin/python experiments/SWE_bench_pro/evaluate_v1.py --nop  --dataset ...                           # empty patch must fail
"""
import argparse
import ast
import json
import shutil
import subprocess
import sys
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from SWE_bench_pro import pro_data  # noqa: E402
from SWE_bench_pro.evaluate import strip_binary_hunks  # noqa: E402

RAW = "https://raw.githubusercontent.com/scaleapi/SWE-bench_Pro-os/main/{path}"


def _fetch(path: str, dest: Path) -> Path:
    if not dest.exists() or dest.stat().st_size == 0:
        dest.parent.mkdir(parents=True, exist_ok=True)
        with urllib.request.urlopen(RAW.format(path=path), timeout=60) as r:
            dest.write_bytes(r.read())
    return dest


def env_exports(iid: str, cache: Path) -> str:
    out = []
    for kind in ("base_dockerfile", "instance_dockerfile"):
        f = _fetch(f"dockerfiles/{kind}/{iid}/Dockerfile", cache / "dockerfiles" / kind / iid / "Dockerfile")
        for line in f.read_text().split("\n"):
            line = line.strip()
            if line.startswith("ENV"):
                out.append(line.replace("ENV", "export", 1))
    return "\n".join(out)


def _lst(v):
    if isinstance(v, str):
        try:
            return json.loads(v)
        except json.JSONDecodeError:
            return ast.literal_eval(v)
    return list(v)


def entryscript(r: dict, cache: Path) -> str:
    before = r["before_repo_set_cmd"].strip().split("\n")[-1]
    sel = ",".join(_lst(r["selected_test_files_to_run"]))
    return f"""
{env_exports(r["instance_id"], cache)}
# apply patch
cd /app
git reset --hard {r["base_commit"]}
git checkout {r["base_commit"]}
git apply -v /workspace/patch.diff
{before}
# run test and save stdout and stderr to separate files
bash /workspace/run_script.sh {sel} > /workspace/stdout.log 2> /workspace/stderr.log
# run parsing script
python /workspace/parser.py /workspace/stdout.log /workspace/stderr.log /workspace/output.json
"""


def eval_one(iid: str, patch: str, ws_root: Path, cache: Path, timeout: int, network: str = "none") -> dict:
    r = pro_data.row(iid)
    ws = ws_root / iid
    if ws.exists():
        shutil.rmtree(ws)
    ws.mkdir(parents=True)
    scripts = pro_data.eval_scripts_dir(iid, cache)  # official V1 run_scripts/<iid>/{run_script.sh,parser.py}
    for n in ("run_script.sh", "parser.py"):
        shutil.copy(scripts / n, ws / n)
    (ws / "patch.diff").write_text(strip_binary_hunks(patch) if patch.strip() else "")
    (ws / "entryscript.sh").write_text(entryscript(r, cache))
    res = {"instance_id": iid, "resolved": False, "status": "ERROR"}
    t0 = time.time()
    try:
        p = subprocess.run(
            ["docker", "run", "--rm", "--platform", "linux/amd64", "--network", network,
             "-v", f"{ws.resolve()}:/workspace", "--entrypoint", "/bin/bash", r["docker_image"],
             "-c", "bash /workspace/entryscript.sh > /workspace/entry.log 2>&1"],
            capture_output=True, text=True, timeout=timeout,
        )
    except subprocess.TimeoutExpired:
        res["status"] = "TIMEOUT"
        return res
    res["eval_seconds"] = round(time.time() - t0, 1)
    out = ws / "output.json"
    if not out.exists():
        res["status"] = "NO_OUTPUT"
        res["docker_stderr"] = p.stderr[-500:]
        return res
    passed = {t["name"] for t in json.loads(out.read_text()).get("tests", []) if t.get("status") == "PASSED"}
    f2p, p2p = set(_lst(r["fail_to_pass"])), set(_lst(r["pass_to_pass"]))
    res.update(status="DONE", resolved=(f2p | p2p) <= passed,
               apply_failed="error: patch failed" in (ws / "entry.log").read_text(errors="replace"),
               f2p_failed=sorted(f2p - passed), p2p_failed=sorted(p2p - passed), n_f2p=len(f2p), n_p2p=len(p2p))
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--predictions")
    ap.add_argument("--gold", action="store_true")
    ap.add_argument("--nop", action="store_true", help="grade an empty patch (should never resolve)")
    ap.add_argument("--instance-ids", nargs="+")
    ap.add_argument("--dataset", required=True)
    ap.add_argument("--max-workers", type=int, default=3)
    ap.add_argument("--timeout", type=int, default=3600)
    ap.add_argument("--out")
    ap.add_argument("--network", default="none",
                    help="docker network for grading; 'bridge' = official default (some Go images fetch modules at test time)")
    args = ap.parse_args()

    cache = Path(args.dataset)
    rows = pro_data.load_rows(cache)
    ids = args.instance_ids or sorted(rows)
    if args.gold or args.nop:
        preds = {i: (rows[i]["patch"] if args.gold else "") for i in ids}
        out_path = Path(args.out or f"tmp/eval/v1_{'gold' if args.gold else 'nop'}_results.json")
    else:
        preds = {}
        for line in Path(args.predictions).read_text().splitlines():
            if line.strip():
                p = json.loads(line)
                preds[p["instance_id"]] = p.get("model_patch") or ""
        for iid in ids:  # patch captured on disk when the agent budget expired
            f = Path(args.predictions).parent / f"{iid}.diff"
            if not (preds.get(iid) or "").strip() and f.exists():
                preds[iid] = f.read_text()
        out_path = Path(args.out or Path(args.predictions).with_name("eval_v1_results.json"))
    ws_root = out_path.parent / (out_path.stem + "_workspaces")

    results = {}
    with ThreadPoolExecutor(max_workers=args.max_workers) as ex:
        futs = {}
        for iid in ids:
            if not args.nop and not preds.get(iid, "").strip():
                results[iid] = {"instance_id": iid, "resolved": False, "status": "NO_PATCH"}
                continue
            futs[ex.submit(eval_one, iid, preds.get(iid, ""), ws_root, cache, args.timeout, args.network)] = iid
        for f in as_completed(futs):
            r = f.result()
            results[r["instance_id"]] = r
            print(f"[{'RESOLVED' if r['resolved'] else 'unresolved'}] {r['instance_id'][:70]} ({r['status']})", flush=True)

    # one sequential retry for infrastructure failures (OOM-killed test runner under the
    # 8 GB Docker VM, timeouts, no output) -- graded alone so nothing competes for memory
    def _infra(r):
        log = ws_root / r["instance_id"] / "stdout.log"
        tail = log.read_text(errors="replace")[-20000:] if log.exists() else ""
        killed = "Killed" in tail or "signal=SIGKILL" in tail  # OOM: shell kill or jest worker SIGKILL
        return r["status"] in ("TIMEOUT", "NO_OUTPUT", "ERROR") or (not r["resolved"] and killed)
    for iid in [i for i, r in results.items() if r["status"] != "NO_PATCH" and _infra(r)]:
        print(f"[retry alone: infra failure] {iid[:70]}", flush=True)
        r = eval_one(iid, preds.get(iid, ""), ws_root, cache, args.timeout, args.network)
        r["retried"] = True
        results[iid] = r
        print(f"[{'RESOLVED' if r['resolved'] else 'unresolved'}] {iid[:70]} ({r['status']}, retry)", flush=True)

    n = sum(r["resolved"] for r in results.values())
    summary = {"total": len(ids), "resolved": n, "resolve_rate": round(n / max(1, len(ids)), 4),
               "by_status": {s: sum(r["status"] == s for r in results.values()) for s in {r["status"] for r in results.values()}}}
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps({"summary": summary, "results": results}, indent=2))
    print(json.dumps(summary, indent=2))
    print(f"Wrote {out_path}")


if __name__ == "__main__":
    main()
