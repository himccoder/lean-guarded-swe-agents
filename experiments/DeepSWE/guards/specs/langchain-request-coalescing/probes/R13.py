from lib import *

need_feature()
import langchain_core.runnables as rr

ORIGINAL = {
    "chain", "AddableDict", "ConfigurableField", "ConfigurableFieldSingleOption",
    "ConfigurableFieldMultiOption", "ConfigurableFieldSpec", "ensure_config", "run_in_executor",
    "patch_config", "RouterInput", "RouterRunnable", "Runnable", "RunnableSerializable",
    "RunnableBinding", "RunnableBranch", "RunnableConfig", "RunnableGenerator", "RunnableLambda",
    "RunnableMap", "RunnableParallel", "RunnablePassthrough", "RunnableAssign", "RunnablePick",
    "RunnableSequence", "RunnableWithFallbacks", "RunnableWithMessageHistory", "get_config_list",
    "aadd", "add",
}
NEW = {"CoalesceBackend", "CoalesceStats", "InMemoryCoalesceBackend"}
got = set(rr.__all__)
if got != ORIGINAL | NEW:
    fail(f"langchain_core.runnables.__all__ must be the previous exports plus exactly {sorted(NEW)}; "
         f"extra: {sorted(got - ORIGINAL - NEW)}, missing: {sorted((ORIGINAL | NEW) - got)}")
for n in NEW:
    if not hasattr(rr, n):
        fail(f"{n} listed in __all__ but not importable from langchain_core.runnables")
ok()
