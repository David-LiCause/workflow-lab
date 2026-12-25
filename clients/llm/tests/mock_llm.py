"""MockLLM: a scripted stand-in for LLM in unit tests (no API key needed). Not exported."""

from __future__ import annotations

from typing import Any, TypeVar

from clients.llm import Message, Usage

S = TypeVar("S")


class MockLLM:
    """Returns pre-scripted replies in order.

    ``replies`` answer ``complete``. ``structured_replies`` answer ``complete_structured``: each
    is an instance of the requested schema, a dict validated against it, or an exception to raise.
    Every call of either kind is recorded in ``calls``, and adds ``input_tokens``,
    ``output_tokens`` and ``cost_usd`` (0 by default) to the ``usage`` it is given.
    """

    def __init__(
        self,
        replies: list[Message | str] | None = None,
        *,
        structured_replies: list[Any] | None = None,
        model: str = "mock",
        input_tokens: int = 0,
        output_tokens: int = 0,
        cost_usd: float = 0.0,
    ) -> None:
        self._replies = [
            Message(role="assistant", content=r) if isinstance(r, str) else r
            for r in (replies or [])
        ]
        self._structured_replies = list(structured_replies or [])
        self.model = model
        self.calls: list[list[Message]] = []
        self._per_call = Usage(
            input_tokens=input_tokens, output_tokens=output_tokens, cost_usd=cost_usd
        )

    def complete(self, messages: list[Message], *, usage: Usage | None = None) -> Message:
        self._record(messages, usage)
        return self._replies.pop(0)

    def complete_structured(
        self, messages: list[Message], schema: type[S], *, usage: Usage | None = None
    ) -> S:
        self._record(messages, usage)
        reply = self._structured_replies.pop(0)
        if isinstance(reply, BaseException):
            raise reply
        if isinstance(reply, dict):
            return schema.model_validate(reply)  # type: ignore[attr-defined]
        return reply

    def _record(self, messages: list[Message], usage: Usage | None) -> None:
        self.calls.append(list(messages))
        if usage is not None:
            usage.input_tokens += self._per_call.input_tokens
            usage.output_tokens += self._per_call.output_tokens
            usage.cost_usd += self._per_call.cost_usd
