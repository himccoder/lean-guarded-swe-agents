"""Pier agent: mini-swe-agent with context compaction (see mswea_compaction.py).

Pier runs mini-swe-agent inside the task container. Before mini-swe-agent starts, this agent:
- writes mswea_compaction.py into the tool environment that mini-swe-agent was installed into, and
- points mini-swe-agent's model class at mswea_compaction.CompactingLitellmModel.

Everything else (install, prompts, config, trajectory conversion) is Pier's MiniSweAgent unchanged.
CompactingLitellmModel subclasses LitellmModel, the class both our DeepSeek runs and the
self-hosted runs (`model_class=litellm`) already use.

Use (run_agent.sh does this when COMPACTION=1):
  PYTHONPATH=experiments/DeepSWE pier run ... --agent-import-path pier_ext_compaction:CompactingMiniSweAgent \
      --ak 'compaction={"compaction_context_window": 262144}'
Pass the agent only through --agent-import-path. If `--agent mini-swe-agent` is also given, Pier uses the
built-in agent and ignores this one.

Compaction settings go in the `compaction` kwarg as a JSON object, keyed by CompactionConfig field names.
Anything not given keeps the CompactionConfig defaults: window 262144, trigger 0.85, keep 40000 recent tokens.
"""

import json
import shlex
import uuid
from pathlib import Path
from typing import Any

from pier.agents.installed.mini_swe_agent import MiniSweAgent
from pier.environments.base import BaseEnvironment
from pier.models.agent.context import AgentContext

_MODULE_SRC = (Path(__file__).parent / "mswea_compaction.py").read_text()
_MODEL_CLASS = "mswea_compaction.CompactingLitellmModel"


class CompactingMiniSweAgent(MiniSweAgent):
    def __init__(self, compaction: dict[str, Any] | None = None, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._compaction = dict(compaction or {})
        bad = [k for k in self._compaction if not k.startswith("compaction_")]
        if bad:
            raise ValueError(f"compaction settings must be CompactionConfig fields (compaction_*): {bad}")

    @property
    def _model_class_override(self) -> str | None:
        return _MODEL_CLASS

    def _build_config_flags(self, *, custom_config_path: str | None = None) -> str:
        flags = super()._build_config_flags(custom_config_path=custom_config_path)
        for key, value in self._compaction.items():
            flags += f"-c model.{key}={shlex.quote(json.dumps(value))} "
        return flags

    async def run(self, instruction: str, environment: BaseEnvironment, context: AgentContext) -> None:
        marker = f"MSWEA_COMPACTION_EOF_{uuid.uuid4().hex[:8]}"
        install = (
            '. "$HOME/.local/bin/env"\n'
            'python_bin="$(head -n 1 "$(command -v mini-swe-agent)" | sed \'s/^#!//\')"\n'
            'site="$("$python_bin" -c \'import sysconfig; print(sysconfig.get_paths()["purelib"])\')"\n'
            f"cat > \"$site/mswea_compaction.py\" << '{marker}'\n{_MODULE_SRC}\n{marker}\n"
            f'"$python_bin" -c "from mswea_compaction import CompactingLitellmModel; print(\'compaction module OK\')"\n'
        )
        await self.exec_as_agent(environment, command=install)
        await super().run(instruction, environment, context)
