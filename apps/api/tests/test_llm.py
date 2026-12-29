from types import SimpleNamespace

import openai
import pytest
from fastapi import HTTPException

from app.core import llm
from app.core.config import openai_model


@pytest.fixture(autouse=True)
def fresh_client():
    # The client is cached; reset it so each test sees its own environment.
    llm.get_llm_client.cache_clear()
    yield
    llm.get_llm_client.cache_clear()


class FakeClient:
    def __init__(self):
        self.calls: list[dict] = []

        def create(**kwargs):
            self.calls.append(kwargs)
            return "completion"

        self.chat = SimpleNamespace(completions=SimpleNamespace(create=create))


def test_model_comes_from_openai_model(monkeypatch):
    monkeypatch.setenv("OPENAI_MODEL", "gpt-6-luna")
    assert openai_model() == "gpt-6-luna"


@pytest.mark.parametrize("value", [None, ""])
def test_model_defaults_to_gpt_6_luna(monkeypatch, value):
    if value is None:
        monkeypatch.delenv("OPENAI_MODEL", raising=False)
    else:
        monkeypatch.setenv("OPENAI_MODEL", value)
    assert openai_model() == "gpt-6-luna"


def test_client_uses_openai_api_key(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "sk-test")
    client = llm.get_llm_client()
    assert isinstance(client, openai.OpenAI)
    assert client.api_key == "sk-test"
    assert llm.get_llm_client() is client  # shared, not rebuilt per call


@pytest.mark.parametrize("value", [None, ""])
def test_missing_key_raises(monkeypatch, value):
    if value is None:
        monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    else:
        monkeypatch.setenv("OPENAI_API_KEY", value)
    with pytest.raises(llm.LLMNotConfiguredError, match="OPENAI_API_KEY"):
        llm.get_llm_client()


def test_dependency_answers_503_without_key(monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    with pytest.raises(HTTPException) as exc:
        llm.get_llm()
    assert exc.value.status_code == 503
    assert "OPENAI_API_KEY" in exc.value.detail


def test_chat_completion_uses_configured_model(monkeypatch):
    monkeypatch.setenv("OPENAI_MODEL", "gpt-6-luna")
    fake = FakeClient()
    messages = [{"role": "user", "content": "hi"}]

    assert llm.chat_completion(messages, client=fake, max_completion_tokens=100) == "completion"
    assert fake.calls == [
        {"messages": messages, "model": "gpt-6-luna", "max_completion_tokens": 100}
    ]


def test_chat_completion_model_can_be_overridden():
    fake = FakeClient()
    llm.chat_completion([{"role": "user", "content": "hi"}], client=fake, model="other-model")
    assert fake.calls[0]["model"] == "other-model"


def test_tools_turn_off_reasoning_unless_set():
    tools = [{"type": "function", "function": {"name": "f", "parameters": {"type": "object"}}}]
    fake = FakeClient()

    llm.chat_completion([{"role": "user", "content": "hi"}], client=fake, tools=tools)
    llm.chat_completion(
        [{"role": "user", "content": "hi"}], client=fake, tools=tools, reasoning_effort="low"
    )
    llm.chat_completion([{"role": "user", "content": "hi"}], client=fake)

    assert fake.calls[0]["reasoning_effort"] == "none"
    assert fake.calls[1]["reasoning_effort"] == "low"
    assert "reasoning_effort" not in fake.calls[2]


def test_chat_completion_uses_shared_client(monkeypatch):
    fake = FakeClient()
    monkeypatch.setattr(llm, "get_llm_client", lambda: fake)
    llm.chat_completion([{"role": "user", "content": "hi"}])
    assert len(fake.calls) == 1
