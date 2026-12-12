"""`docker exec` client for SWE-Bench-Pro images.

Differences from the SWE-bench-Verified client (`SWE_bench_verified/docker_exec_client.py`):
  * images come from the dataset's `docker_image` field (ghcr.io/scaleapi/swe-bench_pro-v2:...)
  * they are amd64-only -> `--platform linux/amd64` (runs under emulation on Apple Silicon)
  * the repo lives at /app (not /testbed); there is no conda env and no `pip install -e`
  * setup resets the repo to `base_commit` only. The hidden test patch is NOT applied
    (the agent must never see it; it is applied only at evaluation time).
"""
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from mcp_client.client import MCPClient  # noqa: E402
from SWE_bench_verified.docker_exec_client import DockerExecClient  # noqa: E402

from SWE_bench_pro import pro_data  # noqa: E402

REPO_PATH = "/app"


class ProDockerExecClient(DockerExecClient):
    def __init__(self, image: str, container_id=None):
        MCPClient.__init__(self, connect=False)
        self.image = image
        self._row = pro_data.row_by_image(image)
        if container_id:
            self._container_id = container_id
        else:
            result = subprocess.run(
                # --network none: official V2 locked protocol ("agent phase is offline").
                # The LLM is called from the host, so the sandbox needs no network; with it,
                # the agent downloaded upstream fixes from GitHub/PyPI (leakage).
                ["docker", "run", "-d", "--rm", "--platform", "linux/amd64", "--network", "none",
                 "-w", REPO_PATH, "--entrypoint", "/bin/bash", image,
                 "-c", "sleep 14400"],
                capture_output=True, text=True, timeout=600,
            )
            if result.returncode != 0:
                raise RuntimeError(f"Failed to start container from {image}: {result.stderr}")
            self._container_id = result.stdout.strip()
        self._session_id = self._container_id
        print(f"[ProDockerExecClient] Container started: {self._container_id[:12]}")
        if not container_id:
            self._setup_container()

    def _setup_container(self):
        base = self._row["base_commit"]
        if str(self._row.get("version", "")).startswith("1"):
            # V1 images (jefzda/sweap-images) are full upstream clones: the fixing commit and all
            # later history are reachable (`git log master`). Strip everything not reachable from
            # base_commit in the AGENT sandbox only; grading uses a fresh, unmodified V1 container.
            script = Path(__file__).resolve().parent / "sanitize_git.sh"
            for cmd in (["docker", "cp", str(script), f"{self._container_id}:/tmp/.sanitize_git.sh"],
                        ["docker", "exec", self._container_id, "bash", "/tmp/.sanitize_git.sh", REPO_PATH, base],
                        ["docker", "exec", self._container_id, "rm", "-f", "/tmp/.sanitize_git.sh"]):
                r = subprocess.run(cmd, capture_output=True, text=True, timeout=1800)
                if r.returncode != 0:
                    raise RuntimeError(f"V1 git sanitization failed ({cmd[1]}): {r.stderr[:800]}")
            print("[ProDockerExecClient] V1 image: git history sanitized to base_commit")
        setup_cmd = " && ".join([
            f"git config --global --add safe.directory {REPO_PATH}",
            f"cd {REPO_PATH}",
            f"git reset -q --hard {base}",
            f"git checkout -q {base}",
            # Snapshot pre-existing untracked files so they are never mistaken
            # for agent-created files at patch-extraction time.
            "git ls-files --others --exclude-standard > /tmp/.preexisting_untracked",
        ])
        result = self._exec_shell_run({"text": setup_cmd, "cwd": REPO_PATH})
        if result.get("returncode", -1) != 0:
            raise RuntimeError(f"Pro container setup failed: {result.get('output', '')[:800]}")
        print("[ProDockerExecClient] Container setup complete (repo at base_commit)")

    @staticmethod
    def resolve_image_name(instance_id: str) -> str:
        return pro_data.row(instance_id)["docker_image"]
