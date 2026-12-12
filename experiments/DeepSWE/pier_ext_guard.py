"""Pier agent: mini-swe-agent with the submission gate of mswea_guard.py (control arm and guard arm).

Before mini-swe-agent starts, this agent writes mswea_guard.py into the tool environment mini-swe-agent was
installed into, and points mini-swe-agent's environment class at mswea_guard.GuardedLocalEnvironment.
Everything else (install, prompts, model, trajectory conversion) is Pier's MiniSweAgent unchanged.

Guard arm (guard_mode=guard): before mini-swe-agent starts, the task's spec dir (guards/specs/<task>) and the Lean
decision binary (guards/lean/build/guard_decide, linux/amd64) are uploaded into mswea_guard_data/ next to the module,
inside mini-swe-agent's own tool environment, where the agent has no reason to look. The gate copies the spec to /guard
only while a check runs.

Use (run_agent.sh does this when GUARD_MODE is set):
  PYTHONPATH=experiments/DeepSWE pier run ... --agent-import-path pier_ext_guard:GuardedMiniSweAgent \
      --ak guard_mode=control --ak guard_max_rejections=1
"""

import json
import shlex
import uuid
from pathlib import Path

from pier.agents.installed.mini_swe_agent import MiniSweAgent
from pier.environments.base import BaseEnvironment
from pier.models.agent.context import AgentContext

_MODULE_SRC = (Path(__file__).parent / "mswea_guard.py").read_text()
_ENV_CLASS = "mswea_guard.GuardedLocalEnvironment"
_GUARDS = Path(__file__).parent / "guards"


class GuardedMiniSweAgent(MiniSweAgent):
    def __init__(self, guard_mode: str = "control", guard_max_rejections: int | str = 1, guard_policy: str = "default",
                 guard_specs: str = "", *args, **kwargs):
        super().__init__(*args, **kwargs)
        if guard_mode not in {"off", "control", "guard"}:
            raise ValueError(f"guard_mode must be off, control or guard, not {guard_mode!r}")
        self._guard_mode = guard_mode
        self._guard_max_rejections = int(guard_max_rejections)
        self._guard_policy = guard_policy
        self._guard_specs = Path(guard_specs) if guard_specs else _GUARDS / "specs"

    def _build_config_flags(self, *, custom_config_path: str | None = None) -> str:
        flags = super()._build_config_flags(custom_config_path=custom_config_path)
        for key, value in (("environment_class", _ENV_CLASS), ("guard_mode", self._guard_mode),
                           ("guard_max_rejections", self._guard_max_rejections),
                           ("guard_policy", self._guard_policy)):
            flags += f"-c environment.{key}={shlex.quote(json.dumps(value))} "
        return flags

    async def run(self, instruction: str, environment: BaseEnvironment, context: AgentContext) -> None:
        marker = f"MSWEA_GUARD_EOF_{uuid.uuid4().hex[:8]}"
        install = (
            '. "$HOME/.local/bin/env"\n'
            'python_bin="$(head -n 1 "$(command -v mini-swe-agent)" | sed \'s/^#!//\')"\n'
            'site="$("$python_bin" -c \'import sysconfig; print(sysconfig.get_paths()["purelib"])\')"\n'
            f"cat > \"$site/mswea_guard.py\" << '{marker}'\n{_MODULE_SRC}\n{marker}\n"
            f'"$python_bin" -c "from mswea_guard import GuardedLocalEnvironment; print(\'guard module OK\')"\n'
        )
        await self.exec_as_agent(environment, command=install)
        if self._guard_mode == "guard":
            await self._install_bundle(environment)
        await super().run(instruction, environment, context)

    def _spec_dir(self, environment: BaseEnvironment) -> Path | None:
        name = environment.environment_name or ""
        for cand in (name, name.split("__")[0], name.split("/")[-1]):
            if cand and (self._guard_specs / cand / "spec.json").is_file():
                return self._guard_specs / cand
        return None

    async def _install_bundle(self, environment: BaseEnvironment) -> None:
        spec = self._spec_dir(environment)
        binary = _GUARDS / "lean" / "build" / "guard_decide"
        if spec is None or not binary.is_file():
            # The gate then finds no bundle and fails open (accepts); the event log records it.
            print(f"[pier_ext_guard] WARNING: no spec for {environment.environment_name!r} or no binary; guard inactive")
            return
        up = f"/tmp/.mswea_guard_up_{uuid.uuid4().hex[:8]}"
        await self.exec_as_agent(environment, command=f"mkdir -p {up}")
        await environment.upload_dir(spec, f"{up}/spec")
        await environment.upload_file(binary, f"{up}/guard_decide")
        move = (
            '. "$HOME/.local/bin/env"\n'
            'python_bin="$(head -n 1 "$(command -v mini-swe-agent)" | sed \'s/^#!//\')"\n'
            'site="$("$python_bin" -c \'import sysconfig; print(sysconfig.get_paths()["purelib"])\')"\n'
            'rm -rf "$site/mswea_guard_data" && mkdir -p "$site/mswea_guard_data"\n'
            f'mv {up}/spec "$site/mswea_guard_data/spec" && mv {up}/guard_decide "$site/mswea_guard_data/guard_decide"\n'
            f'rm -rf {up}; chmod +x "$site/mswea_guard_data/guard_decide"\n'
            'printf "policy default\\n" | "$site/mswea_guard_data/guard_decide" | head -1\n'
            'echo "guard bundle OK: $(ls "$site/mswea_guard_data/spec/probes" | wc -l) probe files"\n'
        )
        await self.exec_as_agent(environment, command=move)
