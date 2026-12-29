"""Connection to the OpenAI API, shared by every backend module that needs an LLM.

Configuration comes from the environment (the repo-root .env is loaded by
``app.core.config``):

- ``OPENAI_API_KEY``: required.
- ``OPENAI_MODEL``: the model to call, default ``gpt-6-luna``.

Use it from a route through the ``get_llm`` dependency, which answers 503 when
the key is missing, or call ``chat_completion`` / ``get_llm_client`` from service
code. Tests replace ``get_llm`` with ``app.dependency_overrides`` or pass a fake
client to ``chat_completion``.
"""

from collections.abc import Iterable
from functools import lru_cache
from typing import Any

import openai
from fastapi import HTTPException, status
from openai.types.chat import ChatCompletion, ChatCompletionMessageParam

from app.core.config import openai_api_key, openai_model


class LLMNotConfiguredError(RuntimeError):
    """OPENAI_API_KEY is not set."""


@lru_cache
def get_llm_client() -> openai.OpenAI:
    """The shared OpenAI client, created on first use.

    The SDK's defaults apply: 2 retries on connection errors, 429s and 5xx responses.
    """
    key = openai_api_key()
    if key is None:
        raise LLMNotConfiguredError("OPENAI_API_KEY is not set. Add it to the repo-root .env.")
    return openai.OpenAI(api_key=key)


def get_llm() -> openai.OpenAI:
    """FastAPI dependency: the shared OpenAI client, or 503 when it is not configured."""
    try:
        return get_llm_client()
    except LLMNotConfiguredError as exc:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, str(exc)) from exc


def chat_completion(
    messages: Iterable[ChatCompletionMessageParam],
    *,
    client: openai.OpenAI | None = None,
    **params: Any,
) -> ChatCompletion:
    """Call Chat Completions on the configured model.

    ``params`` go to ``client.chat.completions.create`` unchanged (``tools``,
    ``max_completion_tokens``, ``response_format``, ...); pass ``model`` to
    override OPENAI_MODEL for one call. API errors are raised as the SDK's typed
    exceptions (``openai.AuthenticationError``, ``openai.RateLimitError``, ...).
    """
    params.setdefault("model", openai_model())
    if params.get("tools"):
        # gpt-6-luna rejects function tools in Chat Completions at its default reasoning
        # effort ("function tools conflict with the default 'reasoning_effort'").
        # Reasoning across tool turns needs the Responses API instead.
        params.setdefault("reasoning_effort", "none")
    return (client or get_llm_client()).chat.completions.create(messages=messages, **params)
