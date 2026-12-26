"""Builds every stage agent with the same model settings and safety stack.
This file is the lab's single front door to the model (lifecycle component 4, model gateway)."""
from langchain.agents import create_agent
from langchain.agents.middleware import (HumanInTheLoopMiddleware, ModelCallLimitMiddleware,
                                         PIIMiddleware, ToolCallLimitMiddleware)
from langchain.chat_models import init_chat_model
from langgraph.checkpoint.memory import InMemorySaver
from pydantic import BaseModel

from lab import settings
from lab.guards import GuardMiddleware, can_write
from lab.settings import MAX_MODEL_CALLS, MAX_TOOL_CALLS, MODEL, ROOT

STANDARDS = (ROOT / "AGENTS.md").read_text(encoding="utf-8")

if settings.CACHE:                                   # Section 8.5 · lifecycle 2 (exact cache, lab only)
    from langchain_core.caches import InMemoryCache
    from langchain_core.globals import set_llm_cache
    set_llm_cache(InMemoryCache())


def system_prompt(stage: str) -> str:
    return STANDARDS + "\n\n" + (ROOT / "lab" / "prompts" / f"{stage}.md").read_text(encoding="utf-8")


def _hardening() -> list:
    """Section 8.5 · lifecycle 4: retries and a fallback model. Optional; skipped if the
    installed langchain version does not provide these middleware classes."""
    extra = []
    try:
        from langchain.agents.middleware import ToolRetryMiddleware
        extra.append(ToolRetryMiddleware(max_retries=settings.MODEL_RETRIES))
    except ImportError:
        pass
    if settings.FALLBACK_MODEL:
        try:
            from langchain.agents.middleware import ModelFallbackMiddleware
            extra.append(ModelFallbackMiddleware(settings.FALLBACK_MODEL))
        except ImportError:
            print("Warning: ModelFallbackMiddleware not available in this langchain version.")
    return extra


def build_agent(stage: str, tools: list, response_format=None, system_tool_names=frozenset()):
    # Structured output via a tool call (ToolStrategy), not provider "json mode". json mode and tool
    # calling cannot be combined on some providers (e.g. Groq returns 400); the tool strategy works
    # wherever tool calling does, so the same schema-validated output is portable across providers.
    if isinstance(response_format, type) and issubclass(response_format, BaseModel):
        from langchain.agents.structured_output import ToolStrategy
        response_format = ToolStrategy(response_format)
    gated = {t.name for t in tools if t.name in system_tool_names and can_write(t.name)}
    middleware = [
        ModelCallLimitMiddleware(run_limit=MAX_MODEL_CALLS, exit_behavior="end"),   # cost / loop budget
        ToolCallLimitMiddleware(run_limit=MAX_TOOL_CALLS, exit_behavior="end"),
        PIIMiddleware("email", strategy="redact", apply_to_input=True),            # no guest data
        PIIMiddleware("credit_card", strategy="block", apply_to_input=True),
        GuardMiddleware(set(system_tool_names)),                                   # enforced in code
        *_hardening(),
    ]
    if gated:                                                                      # person approves each write
        middleware.append(HumanInTheLoopMiddleware(
            interrupt_on={n: {"allowed_decisions": ["approve", "reject"]} for n in gated}))
    model_kwargs = dict(temperature=0,                             # repeatable runs
                        timeout=settings.MODEL_TIMEOUT, max_retries=settings.MODEL_RETRIES)
    if settings.MODEL_MAX_TOKENS:                                  # headroom for reasoning models
        model_kwargs["max_tokens"] = settings.MODEL_MAX_TOKENS
    return create_agent(
        model=init_chat_model(MODEL, **model_kwargs),
        tools=tools,
        system_prompt=system_prompt(stage),
        middleware=middleware,
        response_format=response_format,                 # schema-validated output
        checkpointer=InMemorySaver(),                     # required for interrupts
        name=f"{stage}-agent",
    )
