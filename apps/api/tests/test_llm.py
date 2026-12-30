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


# DR-07 v0.6 (spec §4, §13 OQ-15): chat_model() builds a LangChain model on this module's client.
from openai.types.chat import ChatCompletion  # noqa: E402
from openai.types.chat.chat_completion import Choice  # noqa: E402
from openai.types.chat.chat_completion_message import ChatCompletionMessage  # noqa: E402


class _Raw:
    def __init__(self, value):
        self.value = value

    def parse(self):
        return self.value


class FakeOpenAI:
    """Stands in for openai.OpenAI as ChatOpenAI uses it; records options and requests."""

    def __init__(self, reply="hello"):
        self.options, self.calls = [], []
        self.reply = reply
        self.chat = self.completions = self.with_raw_response = self

    def with_options(self, **options):
        self.options.append(options)
        return self

    def _answer(self, **kwargs):
        self.calls.append(kwargs)
        return _Raw(ChatCompletion(
            id="c", created=0, model=kwargs["model"], object="chat.completion",
            choices=[Choice(index=0, finish_reason="stop",
                            message=ChatCompletionMessage(role="assistant", content=self.reply))]))

    create = parse = _answer


def test_chat_model_without_key_raises(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "")
    with pytest.raises(llm.LLMNotConfiguredError):
        llm.chat_model(timeout=5, max_retries=1, max_completion_tokens=100)


def test_chat_model_uses_the_given_client_options_and_model(monkeypatch):
    monkeypatch.setenv("OPENAI_MODEL", "gpt-6-luna")
    fake = FakeOpenAI()
    model = llm.chat_model(timeout=9.5, max_retries=1, max_completion_tokens=800, client=fake)
    reply = model.invoke([("user", "hi")])
    assert reply.content == "hello"
    assert fake.options == [{"timeout": 9.5, "max_retries": 1}]
    [call] = fake.calls
    assert call["model"] == "gpt-6-luna"
    assert call["max_completion_tokens"] == 800
    assert call["reasoning_effort"] == "none"
    assert call["messages"] == [{"role": "user", "content": "hi"}]


def test_chat_model_uses_the_shared_client_by_default(monkeypatch):
    fake = FakeOpenAI()
    monkeypatch.setattr(llm, "get_llm_client", lambda: fake)
    llm.chat_model(timeout=5, max_retries=1, max_completion_tokens=100).invoke([("user", "hi")])
    assert len(fake.calls) == 1


def test_chat_model_never_builds_a_client_of_its_own(monkeypatch):
    def refuse(*args, **kwargs):
        raise AssertionError("chat_model built its own OpenAI client")

    monkeypatch.setattr(openai, "OpenAI", refuse)
    monkeypatch.setattr(openai, "AsyncOpenAI", refuse)
    llm.chat_model(timeout=5, max_retries=1, max_completion_tokens=100, client=FakeOpenAI())


def test_chat_model_api_errors_keep_the_sdk_types():
    class Failing(FakeOpenAI):
        def _answer(self, **kwargs):
            raise openai.RateLimitError("slow down", response=_response(429), body=None)

        create = parse = _answer

    model = llm.chat_model(timeout=5, max_retries=1, max_completion_tokens=100, client=Failing())
    with pytest.raises(openai.RateLimitError):
        model.invoke([("user", "hi")])


def test_chat_model_with_tools_stays_on_chat_completions(monkeypatch):
    """LangChain moves gpt-6 models with tools to the Responses API unless told not to."""
    monkeypatch.setenv("OPENAI_MODEL", "gpt-6-luna")
    fake = FakeOpenAI()
    tool = {"type": "function", "function": {
        "name": "get_route_stats", "description": "d", "strict": True,
        "parameters": {"type": "object", "properties": {}, "required": [], "additionalProperties": False}}}
    schema = {"type": "json_schema", "json_schema": {"name": "s", "strict": True, "schema": {
        "type": "object", "properties": {}, "required": [], "additionalProperties": False}}}
    model = llm.chat_model(timeout=5, max_retries=1, max_completion_tokens=100, client=fake)
    model.bind_tools([tool], strict=True).bind(response_format=schema).invoke([("user", "hi")])
    [call] = fake.calls
    assert [t["function"]["name"] for t in call["tools"]] == ["get_route_stats"]
    assert call["response_format"] == schema
    assert not hasattr(fake, "responses")


def _response(status_code):
    import httpx

    return httpx.Response(status_code, request=httpx.Request("POST", "https://example.invalid/v1"))
