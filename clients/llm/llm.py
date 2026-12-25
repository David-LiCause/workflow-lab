"""Claude client, using the Anthropic API's structured output."""

from __future__ import annotations

import logging
import threading
from typing import Any, Literal, TypeVar

from pydantic import BaseModel, Field

S = TypeVar("S", bound=BaseModel)

DEFAULT_MODEL = "claude-haiku-5-5"

_logger = logging.getLogger(__name__)

# One price updater for the process, started by the first LLM with a real client.
_price_updates: Any = None
_price_updates_lock = threading.Lock()


class Message(BaseModel):
    """One message in a conversation with the model."""

    role: Literal["system", "user", "assistant"] = Field(description="Who the message is from.")
    content: str = Field("", description="The message text.")


class Usage(BaseModel):
    """Tokens and estimated cost, added up over the calls it is passed to."""

    input_tokens: int = Field(0, ge=0, description="Input tokens.")
    output_tokens: int = Field(0, ge=0, description="Output tokens, including thinking.")
    cost_usd: float = Field(0.0, ge=0, description="Estimated cost in USD.")


class ClaudeError(RuntimeError):
    """Claude declined or could not finish the request."""


class LLM:
    """Claude, through the Anthropic Messages API.

    ``.env`` is loaded first if present. Credentials are then resolved by the Anthropic SDK, in
    order: ``api_key`` (if you pass one), ``ANTHROPIC_API_KEY``, ``ANTHROPIC_AUTH_TOKEN``, the
    active ``ant auth login`` profile. So a key is optional on a machine signed in with ``ant``;
    set ``ANTHROPIC_API_KEY`` for unattended runs (CI, cloud jobs). Retries and timeouts are the
    Anthropic SDK's defaults.
    """

    def __init__(
        self,
        model: str = DEFAULT_MODEL,
        *,
        api_key: str | None = None,
        max_tokens: int = 16000,
        client: Any = None,
    ) -> None:
        self.model = model
        self.max_tokens = max_tokens
        if client is None:
            try:
                import anthropic
                import genai_prices  # noqa: F401  (checked here, used for costs)
                from dotenv import find_dotenv, load_dotenv
            except ImportError as exc:  # pragma: no cover
                raise ImportError(
                    "LLM needs the Anthropic SDK. Install the extra: uv sync --extra llm"
                ) from exc
            load_dotenv(find_dotenv(usecwd=True))
            client = anthropic.Anthropic(api_key=api_key) if api_key else anthropic.Anthropic()
            _start_price_updates()
        self._client = client

    def complete(self, messages: list[Message], *, usage: Usage | None = None) -> Message:
        """Answer ``messages`` with a text reply from the assistant.

        The call's tokens and cost are added to ``usage``, if given.
        """
        response = self._client.messages.create(
            model=self.model, max_tokens=self.max_tokens, **_split(messages)
        )
        self._add_usage(usage, response)
        _check_stop(response)
        text = "".join(b.text for b in response.content if b.type == "text")
        return Message(role="assistant", content=text)

    def complete_structured(
        self, messages: list[Message], schema: type[S], *, usage: Usage | None = None
    ) -> S:
        """Answer ``messages`` with an instance of the Pydantic model ``schema``.

        The call's tokens and cost are added to ``usage``, if given.
        """
        from anthropic import transform_schema

        # Not messages.parse(): it validates the reply before returning it, so a cut-off reply
        # would raise without its usage being read.
        response = self._client.messages.create(
            model=self.model,
            max_tokens=self.max_tokens,
            output_config={"format": {"type": "json_schema", "schema": transform_schema(schema)}},
            **_split(messages),
        )
        self._add_usage(usage, response)
        _check_stop(response)
        text = next((b.text for b in response.content if b.type == "text"), None)
        if text is None:
            raise ClaudeError("Claude's reply had no text")
        return schema.model_validate_json(text)

    def _add_usage(self, usage: Usage | None, response: Any) -> None:
        """Add one request's tokens and cost to ``usage``. Priced per request, since some models
        cost more per token for long prompts."""
        if usage is None:
            return
        from genai_prices import Usage as PricedTokens
        from genai_prices import calc_price

        tokens = PricedTokens(
            input_tokens=response.usage.input_tokens,
            output_tokens=response.usage.output_tokens,
        )
        usage.input_tokens += response.usage.input_tokens
        usage.output_tokens += response.usage.output_tokens
        try:
            price = calc_price(tokens, self.model, provider_id="anthropic")
        except LookupError:
            _logger.warning("No price for model %r; its cost is counted as 0", self.model)
            return
        usage.cost_usd += float(price.total_price)


def _start_price_updates() -> None:
    """Download current prices in the background. Until then, or if it fails, the prices that
    came with the package are used."""
    global _price_updates
    from genai_prices import UpdatePrices

    with _price_updates_lock:
        if _price_updates is None:
            _price_updates = UpdatePrices()
            _price_updates.start()


def _split(messages: list[Message]) -> dict[str, Any]:
    """Anthropic takes system text as a separate argument, not as a message."""
    system = "\n\n".join(m.content for m in messages if m.role == "system")
    chat = [{"role": m.role, "content": m.content} for m in messages if m.role != "system"]
    kwargs: dict[str, Any] = {"messages": chat}
    if system:
        kwargs["system"] = system
    return kwargs


def _check_stop(response: Any) -> None:
    if response.stop_reason == "refusal":
        raise ClaudeError("Claude declined the request (stop_reason=refusal)")
    if response.stop_reason == "max_tokens":
        raise ClaudeError(
            "Claude's reply was cut off at max_tokens; raise max_tokens or chunk less"
        )
