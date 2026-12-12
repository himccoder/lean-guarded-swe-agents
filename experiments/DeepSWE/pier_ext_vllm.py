"""Pier Docker environment whose egress proxy also allows a self-hosted model's port.

Why: Pier puts each agent container behind a Squid proxy whose config allows only
ports 80 and 443 (`acl Safe_ports port 80 443`). Our self-hosted model (vLLM on
DeltaAI) is reached through an SSH tunnel that listens on a high localhost port of
the Mac (e.g. 28000; macOS won't let a normal user listen on 80). Containers reach
it as http://host.docker.internal:<port>. Checked 2026-12-02: the proxy container can
reach 127.0.0.1-bound Mac ports through host.docker.internal.

What this changes: only the Safe_ports line, adding the ports in
PIER_EXTRA_PROXY_PORTS (space/comma separated). The domain allowlist is untouched:
Pier still allows only the host from OPENAI_BASE_URL, so the agent has no other
network access.

How: Pier's `write_docker_proxy_compose` calls `agent_setup.squid_bootstrap_command()`
through the module global, so wrapping that function at import time takes effect for
every trial created in this process.

Use (run_agent.sh does this when OPENAI_BASE_URL is set):
  PYTHONPATH=experiments/DeepSWE PIER_EXTRA_PROXY_PORTS=28000 \
    pier run ... --environment-import-path pier_ext_vllm:VllmDockerEnvironment
"""

import os
import re

from pier.environments import agent_setup
from pier.environments.docker.docker import DockerEnvironment

_SAFE_PORTS_LINE = "acl Safe_ports port 80 443"
_original_squid_bootstrap_command = agent_setup.squid_bootstrap_command


def _extra_ports() -> list[str]:
    raw = os.environ.get("PIER_EXTRA_PROXY_PORTS", "")
    ports = [p for p in re.split(r"[\s,]+", raw) if p]
    for p in ports:
        if not p.isdigit() or not 0 < int(p) < 65536:
            raise ValueError(f"PIER_EXTRA_PROXY_PORTS has an invalid port: {p!r}")
    return ports


def _squid_bootstrap_command_with_extra_ports() -> str:
    script = _original_squid_bootstrap_command()
    ports = _extra_ports()
    if not ports:
        return script
    if _SAFE_PORTS_LINE not in script:
        raise RuntimeError(
            "Pier's Squid template changed; cannot add extra proxy ports. "
            "Check pier.environments.agent_setup.squid_bootstrap_command."
        )
    return script.replace(_SAFE_PORTS_LINE, f"{_SAFE_PORTS_LINE} {' '.join(ports)}", 1)


agent_setup.squid_bootstrap_command = _squid_bootstrap_command_with_extra_ports


class VllmDockerEnvironment(DockerEnvironment):
    """DockerEnvironment, unchanged except for the proxy port patch above."""
