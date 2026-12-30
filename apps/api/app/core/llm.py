"""Connection to the OpenAI API, shared by every backend module that needs an LLM.

Configuration comes from the environment (the repo-root .env is loaded by
``app.core.config``):

- ``OPENAI_API_KEY``: required.
- ``OPENAI_MODEL``: the model to call, default ``gpt-6-luna``.
- ``OPENAI_EMBEDDING_MODEL``: the embedding model, default ``text-embedding-3-small``.

Use it from a route through the ``get_llm`` dependency, which answers 503 when
the key is missing, or call ``chat_completion`` / ``get_llm_client`` from service
code. Tests replace ``get_llm`` with ``app.dependency_overrides`` or pass a fake
client to ``chat_completion``.
"""

from collections.abc import Iterable, Sequence
from functools import lru_cache
from typing import Any

import openai
from fastapi import HTTPException, status
from openai.types.chat import ChatCompletion, ChatCompletionMessageParam

from app.core.config import openai_api_key, openai_embedding_model, openai_model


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


# DR-07 v0.6 (spec tasks/work/OV-04/DR-07/spec.md §4, §13 OQ-15): a LangChain chat model for
# the investigation agent, built on this module's client so the key and client stay here.
class _NoAsyncClient:
    """Stands in for ChatOpenAI's async client, so that it does not build a second client
    with its own key and connection pool; the agent only calls the model synchronously."""

    def __bool__(self) -> bool:
        return True

    def __getattr__(self, name: str) -> Any:
        raise RuntimeError("chat_model() supports synchronous calls only")


def chat_model(
    *,
    timeout: float,
    max_retries: int,
    max_completion_tokens: int,
    client: openai.OpenAI | None = None,
):
    """A LangChain ``ChatOpenAI`` on ``client`` (default: the shared client) and OPENAI_MODEL.

    Each attempt waits at most ``timeout`` seconds, with ``max_retries`` retries, as the SDK
    applies them through ``with_options``. ``reasoning_effort`` is ``"none"`` because the agent
    binds function tools (see ``chat_completion``); it always uses Chat Completions, never the
    Responses API. Raises ``LLMNotConfiguredError`` with no key.
    API errors come back as the SDK's typed exceptions (LangChain's own error classes subclass
    them). Tests pass a fake client; nothing here opens a connection.
    """
    from langchain_openai import ChatOpenAI

    limited = (client or get_llm_client()).with_options(timeout=timeout, max_retries=max_retries)
    return ChatOpenAI(
        model=openai_model(),
        root_client=limited,
        client=limited.chat.completions,
        root_async_client=_NoAsyncClient(),
        async_client=_NoAsyncClient(),
        api_key="not-used",
        max_completion_tokens=max_completion_tokens,
        reasoning_effort="none",
        max_retries=0,
        # Chat Completions, as `chat_completion` uses (DR-07 spec §6.6: same API). LangChain
        # would otherwise switch gpt-6 models with tools to the Responses API.
        use_responses_api=False,
    )


# DR-06 (spec tasks/work/OV-04/DR-06/spec.md §4, §6.4, §6.5): embeddings for the review index.
EMBEDDING_DIMENSIONS = 256
EMBEDDING_TIMEOUT_SECONDS = 10.0
EMBEDDING_MAX_RETRIES = 1


def create_embeddings(
    texts: Sequence[str],
    *,
    client: openai.OpenAI | None = None,
    model: str | None = None,
    dimensions: int | None = None,
    timeout: float = EMBEDDING_TIMEOUT_SECONDS,
    max_retries: int = EMBEDDING_MAX_RETRIES,
) -> list[list[float]]:
    """Embed ``texts`` with the configured embedding model; one vector per text, in order.

    By default each call waits at most 10 s with 1 retry (the request path, DR-06 spec
    §6.5); the index build passes longer limits for its batches. API errors are raised
    as the SDK's typed exceptions, as in ``chat_completion``.
    """
    texts = list(texts)
    if not texts:
        return []
    limited = (client or get_llm_client()).with_options(
        timeout=timeout, max_retries=max_retries
    )
    response = limited.embeddings.create(
        model=model or openai_embedding_model(),
        input=texts,
        dimensions=dimensions or EMBEDDING_DIMENSIONS,
    )
    vectors = [item.embedding for item in sorted(response.data, key=lambda item: item.index)]
    if len(vectors) != len(texts):
        raise ValueError(f"{len(vectors)} embeddings for {len(texts)} texts")
    return vectors
