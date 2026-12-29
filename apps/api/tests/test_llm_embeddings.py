"""DR-06: create_embeddings in app/core/llm.py (spec tasks/work/OV-04/DR-06/spec.md §4, §6.5).

Every call goes to a fake client built from the SDK's own response types.
"""

import pytest
from openai.types import CreateEmbeddingResponse, Embedding
from openai.types.create_embedding_response import Usage

from app.core import llm


class FakeEmbeddingClient:
    def __init__(self, vectors=None, error=None):
        self.options: list[dict] = []
        self.calls: list[dict] = []
        self.vectors = vectors
        self.error = error
        self.embeddings = self

    def with_options(self, **options):
        self.options.append(options)
        return self

    def create(self, **kwargs):
        self.calls.append(kwargs)
        if self.error is not None:
            raise self.error
        vectors = self.vectors or [[float(i)] * 2 for i, _ in enumerate(kwargs["input"])]
        data = [Embedding(embedding=v, index=i, object="embedding") for i, v in enumerate(vectors)]
        return CreateEmbeddingResponse(data=list(reversed(data)), model=kwargs["model"], object="list",
                                       usage=Usage(prompt_tokens=1, total_tokens=1))


@pytest.fixture(autouse=True)
def fresh_client():
    llm.get_llm_client.cache_clear()
    yield
    llm.get_llm_client.cache_clear()


def test_uses_the_configured_model_256_dimensions_and_the_limits(monkeypatch):
    monkeypatch.setenv("OPENAI_EMBEDDING_MODEL", "embed-x")
    client = FakeEmbeddingClient()
    vectors = llm.create_embeddings(["a", "b", "c"], client=client)
    assert vectors == [[0.0, 0.0], [1.0, 1.0], [2.0, 2.0]]  # in input order, whatever the reply order
    assert client.calls == [{"model": "embed-x", "input": ["a", "b", "c"], "dimensions": 256}]
    assert client.options == [{"timeout": 10.0, "max_retries": 1}]


def test_model_and_dimensions_can_be_overridden():
    client = FakeEmbeddingClient()
    llm.create_embeddings(["a"], client=client, model="m2", dimensions=8)
    assert client.calls[0]["model"] == "m2"
    assert client.calls[0]["dimensions"] == 8


def test_no_texts_makes_no_call():
    client = FakeEmbeddingClient()
    assert llm.create_embeddings([], client=client) == []
    assert client.calls == []


def test_a_reply_with_the_wrong_number_of_vectors_is_refused():
    client = FakeEmbeddingClient(vectors=[[1.0, 0.0]])
    with pytest.raises(ValueError):
        llm.create_embeddings(["a", "b"], client=client)


def test_errors_are_raised_as_the_sdk_raised_them():
    error = RuntimeError("boom")
    with pytest.raises(RuntimeError):
        llm.create_embeddings(["a"], client=FakeEmbeddingClient(error=error))


def test_without_a_key_the_shared_client_is_not_configured(monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    with pytest.raises(llm.LLMNotConfiguredError):
        llm.create_embeddings(["a"])
