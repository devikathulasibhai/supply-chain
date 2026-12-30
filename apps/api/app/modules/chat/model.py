"""One model call, shared by the master and the sub-agents.

The model is LangChain's ``ChatOpenAI`` from ``app.core.llm.chat_model`` (Chat Completions,
key from the environment). Each call waits at most ``CALL_TIMEOUT_SECONDS`` or the time left,
and is retried once here, not by the SDK, so a retry can never run past the deadline.
"""

import json
from collections.abc import Callable
from typing import Any

import openai
from langchain_core.messages import BaseMessage

from app.core.llm import chat_model

CALL_TIMEOUT_SECONDS = 15.0
MAX_COMPLETION_TOKENS = 900


class ModelFailed(Exception):
    """The model could not give a usable answer; ``reason`` is logged, never shown."""

    def __init__(self, reason: str):
        super().__init__(reason)
        self.reason = reason


def retryable(exc: openai.OpenAIError) -> bool:
    """Failures the SDK itself would retry: timeouts, connection errors, 408, 409, 429, 5xx."""
    if isinstance(exc, (openai.APITimeoutError, openai.APIConnectionError)):
        return True
    return isinstance(exc, openai.APIStatusError) and (
        exc.status_code in (408, 409, 429) or exc.status_code >= 500)


def sdk_kind(exc: openai.OpenAIError) -> str:
    """The SDK's error class name, also when LangChain re-raises it as its own subclass."""
    return next(c.__name__ for c in type(exc).__mro__ if c.__module__.startswith("openai"))


def response_format(name: str, schema: dict[str, Any]) -> dict[str, Any]:
    return {"type": "json_schema", "json_schema": {"name": name, "strict": True, "schema": schema}}


def invoke(
    messages: list[BaseMessage],
    *,
    client: openai.OpenAI,
    time_left: Callable[[], float],
    fmt: dict[str, Any],
    tools: list[dict[str, Any]] | None = None,
    tool_choice: str | None = None,
    max_tokens: int = MAX_COMPLETION_TOKENS,
) -> BaseMessage:
    """Call the model once (with one retry), or raise ModelFailed."""

    def attempt(retry: bool) -> BaseMessage:
        left = time_left()
        if left <= 0:
            raise ModelFailed("time_limit")
        llm = chat_model(timeout=min(CALL_TIMEOUT_SECONDS, left), max_retries=0,
                         max_completion_tokens=max_tokens, client=client)
        bound = llm.bind_tools(tools, strict=True, tool_choice=tool_choice) if tools else llm
        try:
            return bound.bind(response_format=fmt).invoke(messages)
        except openai.OpenAIError as exc:
            if retry and retryable(exc) and time_left() > 0:
                return attempt(retry=False)
            raise ModelFailed(sdk_kind(exc)) from exc
        except (AttributeError, IndexError, KeyError, TypeError, ValueError) as exc:
            raise ModelFailed("invalid_output") from exc

    message = attempt(retry=True)
    finish = message.response_metadata.get("finish_reason")
    if finish in ("length", "content_filter"):
        raise ModelFailed(f"finish_{finish}")
    if message.additional_kwargs.get("refusal"):
        raise ModelFailed("refusal")
    return message


def json_content(message: BaseMessage) -> dict[str, Any]:
    """The message's JSON object, or ModelFailed."""
    content = message.content
    try:
        value = json.loads(content if isinstance(content, str) else "")
    except ValueError as exc:
        raise ModelFailed("invalid_output") from exc
    if not isinstance(value, dict):
        raise ModelFailed("invalid_output")
    return value


def tokens(message: BaseMessage) -> int:
    return (getattr(message, "usage_metadata", None) or {}).get("total_tokens", 0) or 0
