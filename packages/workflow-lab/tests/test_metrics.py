"""Tests for the standard component metrics."""

import pytest
from pydantic import BaseModel, ValidationError

from workflow_lab.metrics import Metrics, Result


class Out(BaseModel):
    text: str


def test_metrics_default_to_zero() -> None:
    m = Metrics()
    assert (m.cost_usd, m.duration_s, m.llm_calls, m.input_tokens, m.output_tokens) == (
        0,
        0,
        0,
        0,
        0,
    )
    assert m.service_calls == {}


def test_metrics_reject_negative_values() -> None:
    with pytest.raises(ValidationError):
        Metrics(cost_usd=-1)


def test_result_holds_typed_output_and_metrics() -> None:
    r = Result[Out](output=Out(text="hi"), metrics=Metrics(duration_s=0.5))
    assert r.output.text == "hi"
    assert r.model_dump() == {
        "output": {"text": "hi"},
        "metrics": {
            "cost_usd": 0.0,
            "duration_s": 0.5,
            "llm_calls": 0,
            "input_tokens": 0,
            "output_tokens": 0,
            "service_calls": {},
        },
    }


def test_result_validates_output_type() -> None:
    with pytest.raises(ValidationError):
        Result[Out](output={"wrong": 1}, metrics=Metrics())
