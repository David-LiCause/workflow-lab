import json
import logging
import os
from types import SimpleNamespace

import anthropic
import genai_prices
import httpx2
import pytest
from pydantic import BaseModel, ValidationError

from clients.llm import LLM, ClaudeError, Message, Usage
from clients.llm import llm as llm_module
from clients.llm.tests.mock_llm import MockLLM


def test_mock_llm_returns_scripted_replies_in_order():
    llm = MockLLM(["first", Message(role="assistant", content="second")])
    assert llm.complete([Message(role="user", content="a")]).content == "first"
    assert llm.complete([Message(role="user", content="b")]).content == "second"
    assert len(llm.calls) == 2


class _Item(BaseModel):
    name: str


def test_mock_llm_structured_replies_accept_instances_dicts_and_errors():
    llm = MockLLM(structured_replies=[_Item(name="a"), {"name": "b"}, RuntimeError("boom")])
    assert llm.complete_structured([Message(role="user", content="x")], _Item).name == "a"
    assert llm.complete_structured([Message(role="user", content="x")], _Item) == _Item(name="b")
    with pytest.raises(RuntimeError):
        llm.complete_structured([Message(role="user", content="x")], _Item)
    assert len(llm.calls) == 3
    assert llm.model == "mock"


class _FakeMessages:
    def __init__(
        self,
        stop_reason: str = "end_turn",
        *,
        input_tokens: int = 1000,
        output_tokens: int = 100,
    ) -> None:
        self.stop_reason = stop_reason
        self.input_tokens = input_tokens
        self.output_tokens = output_tokens
        self.kwargs: dict = {}

    def create(self, **kwargs):
        self.kwargs = kwargs
        reply = '{"name": "parsed"}' if "output_config" in kwargs else "hi"
        return SimpleNamespace(
            stop_reason=self.stop_reason,
            content=[SimpleNamespace(type="text", text=reply)],
            usage=SimpleNamespace(input_tokens=self.input_tokens, output_tokens=self.output_tokens),
        )


def _claude(stop_reason: str = "end_turn", *, model: str = "some-model", **tokens):
    messages = _FakeMessages(stop_reason, **tokens)
    llm = LLM(model, client=SimpleNamespace(messages=messages))
    return llm, messages


def test_claude_complete_sends_system_separately():
    llm, fake = _claude()
    reply = llm.complete(
        [Message(role="system", content="be brief"), Message(role="user", content="hello")]
    )
    assert reply == Message(role="assistant", content="hi")
    assert fake.kwargs["model"] == "some-model"
    assert fake.kwargs["system"] == "be brief"
    assert fake.kwargs["messages"] == [{"role": "user", "content": "hello"}]


def test_claude_complete_structured_passes_schema_and_returns_parsed():
    llm, fake = _claude()
    result = llm.complete_structured([Message(role="user", content="hello")], _Item)
    assert result == _Item(name="parsed")
    assert fake.kwargs["output_config"] == {
        "format": {"type": "json_schema", "schema": anthropic.transform_schema(_Item)}
    }
    assert "system" not in fake.kwargs


@pytest.mark.parametrize("stop_reason", ["refusal", "max_tokens"])
def test_claude_raises_when_reply_is_unusable(stop_reason):
    llm, _ = _claude(stop_reason)
    with pytest.raises(ClaudeError):
        llm.complete_structured([Message(role="user", content="hello")], _Item)


def _ask(llm, method: str, usage: Usage | None = None):
    messages = [Message(role="user", content="hello")]
    if method == "complete":
        return llm.complete(messages, usage=usage)
    return llm.complete_structured(messages, _Item, usage=usage)


METHODS = ["complete", "complete_structured"]


@pytest.mark.parametrize("method", METHODS)
def test_usage_gets_tokens_and_cost(method):
    llm, _ = _claude(model="claude-haiku-5-5", input_tokens=1000, output_tokens=100)
    usage = Usage()
    _ask(llm, method, usage)
    assert (usage.input_tokens, usage.output_tokens) == (1000, 100)
    # $0.10 and $0.50 per million input and output tokens
    assert usage.cost_usd == pytest.approx(0.00015)


def test_two_calls_add_up_in_one_usage():
    llm, _ = _claude(model="claude-haiku-5-5", input_tokens=1000, output_tokens=100)
    usage = Usage()
    _ask(llm, "complete", usage)
    _ask(llm, "complete_structured", usage)
    assert (usage.input_tokens, usage.output_tokens) == (2000, 200)
    assert usage.cost_usd == pytest.approx(0.0003)


def test_haiku_costs_more_over_100k_input_tokens():
    llm, _ = _claude(model="claude-haiku-5-5", input_tokens=200_000, output_tokens=1000)
    usage = Usage()
    _ask(llm, "complete", usage)
    assert usage.cost_usd == pytest.approx(0.1025)


def test_each_request_is_priced_on_its_own():
    llm, _ = _claude(model="claude-haiku-5-5", input_tokens=60_000, output_tokens=0)
    usage = Usage()
    _ask(llm, "complete", usage)
    _ask(llm, "complete", usage)
    assert usage.cost_usd == pytest.approx(0.012)  # both under 100k, though 120k together


@pytest.mark.parametrize("method", METHODS)
def test_unknown_model_counts_tokens_and_warns(method, caplog):
    llm, _ = _claude(model="no-such-model")
    usage = Usage()
    with caplog.at_level(logging.WARNING):
        _ask(llm, method, usage)
    assert (usage.input_tokens, usage.output_tokens, usage.cost_usd) == (1000, 100, 0.0)
    assert "no-such-model" in caplog.text


@pytest.mark.parametrize("method", METHODS)
@pytest.mark.parametrize("stop_reason", ["refusal", "max_tokens"])
def test_usage_is_recorded_when_the_reply_is_unusable(method, stop_reason):
    llm, _ = _claude(stop_reason, model="claude-haiku-5-5")
    usage = Usage()
    with pytest.raises(ClaudeError):
        _ask(llm, method, usage)
    assert usage.input_tokens == 1000
    assert usage.cost_usd > 0


def test_default_model_has_a_price():
    usage = genai_prices.Usage(input_tokens=1000, output_tokens=1000)
    price = genai_prices.calc_price(usage, llm_module.DEFAULT_MODEL, provider_id="anthropic")
    assert price.total_price > 0


def _sdk_replying(text: str, stop_reason: str) -> anthropic.Anthropic:
    """The real SDK, answering from memory instead of the network."""
    body = {
        "id": "msg_1",
        "type": "message",
        "role": "assistant",
        "model": "claude-haiku-5-5",
        "content": [{"type": "text", "text": text}],
        "stop_reason": stop_reason,
        "stop_sequence": None,
        "usage": {"input_tokens": 1000, "output_tokens": 100},
    }
    transport = httpx2.MockTransport(lambda request: httpx2.Response(200, content=json.dumps(body)))
    return anthropic.Anthropic(
        api_key="placeholder", http_client=httpx2.Client(transport=transport)
    )


def test_a_cut_off_structured_reply_from_the_sdk_records_usage():
    llm = LLM(client=_sdk_replying('{"name": "par', "max_tokens"))
    usage = Usage()
    with pytest.raises(ClaudeError):
        _ask(llm, "complete_structured", usage)
    assert (usage.input_tokens, usage.output_tokens) == (1000, 100)


def test_a_structured_reply_that_does_not_fit_the_schema_raises_after_recording_usage():
    llm = LLM(client=_sdk_replying('{"other": 1}', "end_turn"))
    usage = Usage()
    with pytest.raises(ValidationError):
        _ask(llm, "complete_structured", usage)
    assert usage.input_tokens == 1000


class _FakeUpdatePrices:
    """Stands in for ``genai_prices.UpdatePrices``: records starts; downloads nothing."""

    started: list[tuple[tuple, dict]] = []

    def start(self, *args, **kwargs):
        _FakeUpdatePrices.started.append((args, kwargs))


@pytest.fixture
def price_updates(monkeypatch):
    _FakeUpdatePrices.started = []
    monkeypatch.setattr(genai_prices, "UpdatePrices", _FakeUpdatePrices)
    monkeypatch.setattr(llm_module, "_price_updates", None)
    return _FakeUpdatePrices.started


def test_price_download_starts_once_with_the_real_client(fake_sdk, price_updates):
    LLM()
    LLM()
    assert price_updates == [((), {})]  # once, and without wait=True


def test_price_download_does_not_start_for_a_passed_client(price_updates):
    _claude()
    assert price_updates == []


class _FakeAnthropic:
    """Stands in for ``anthropic.Anthropic``: records how it was built; no network."""

    instances: list["_FakeAnthropic"] = []

    def __init__(self, **kwargs):
        self.kwargs = kwargs
        self.env_key = os.environ.get("ANTHROPIC_API_KEY")
        self.messages = None
        _FakeAnthropic.instances.append(self)


@pytest.fixture
def fake_sdk(monkeypatch, tmp_path, price_updates):
    """No network, no real credentials, and an empty working dir (so no stray .env)."""
    _FakeAnthropic.instances = []
    monkeypatch.setattr(anthropic, "Anthropic", _FakeAnthropic)
    monkeypatch.setenv("ANTHROPIC_API_KEY", "placeholder")
    monkeypatch.delenv("ANTHROPIC_API_KEY")  # restored (to unset) when the test ends
    monkeypatch.chdir(tmp_path)
    return _FakeAnthropic


def test_claude_passes_an_explicit_api_key_to_the_sdk(fake_sdk):
    LLM(api_key="sk-explicit")
    assert fake_sdk.instances[0].kwargs == {"api_key": "sk-explicit"}


def test_claude_picks_up_a_key_from_dotenv(fake_sdk, tmp_path):
    (tmp_path / ".env").write_text("ANTHROPIC_API_KEY=sk-from-dotenv\n")
    LLM()
    sdk = fake_sdk.instances[0]
    assert sdk.kwargs == {}  # the SDK reads the env var itself
    assert sdk.env_key == "sk-from-dotenv"


def test_claude_without_a_key_builds_the_client_without_api_key(fake_sdk):
    LLM()
    assert fake_sdk.instances[0].kwargs == {}  # SDK falls back to `ant auth login`
