import json
import sys
from types import SimpleNamespace

import pytest
from pydantic import BaseModel

from factory.llm_client import DEFAULT_MODEL, LLMClient, ProviderConfigurationError


class Output(BaseModel):
    value: str


@pytest.mark.parametrize("status", [401, 403, 404])
def test_configuration_failure_is_immediate_and_redacted(scratch_path, monkeypatch, status):
    monkeypatch.setenv("GROQ_API_KEY", "unit-test-secret")
    monkeypatch.delenv("FACTORY_MODEL", raising=False)
    monkeypatch.setattr("factory.llm_client.load_dotenv", lambda: None)
    calls = []

    class ProviderError(Exception):
        status_code = status

    def completion(**params):
        calls.append(params["model"])
        raise ProviderError("provider echoed unit-test-secret")

    monkeypatch.setitem(sys.modules, "litellm", SimpleNamespace(completion=completion))
    log = scratch_path / "usage.jsonl"
    client = LLMClient(log)
    with pytest.raises(ProviderConfigurationError, match=f"HTTP {status}") as failure:
        client.ask("spec", "Return JSON.", {}, Output)
    assert calls == [DEFAULT_MODEL]
    assert "unit-test-secret" not in str(failure.value)
    assert "unit-test-secret" not in log.read_text()
    assert json.loads(log.read_text())["status"] == "provider_configuration_error"



@pytest.mark.parametrize(
    ("detail", "delay", "attempts", "sleeps", "match"),
    [
        ("Token rate limit", "12.5", 3, [12.5, 12.5], "HTTP 429 after 3 attempts"),
        ("Requests per day exceeded", "120", 1, [], "Retry after 120 seconds"),
        ("Request too large for model", "2", 1, [], "request as too large"),
    ],
)
def test_groq_rate_limit_wait_and_stop(scratch_path, monkeypatch, detail, delay, attempts, sleeps, match):
    from factory.llm_client import ProviderRateLimitError

    monkeypatch.setenv("GROQ_API_KEY", "unit-test-secret")
    monkeypatch.delenv("FACTORY_MODEL", raising=False)
    monkeypatch.setattr("factory.llm_client.load_dotenv", lambda: None)
    waited = []
    monkeypatch.setattr("factory.llm_client.time.sleep", waited.append)
    calls = []

    class RateLimitError(Exception):
        status_code = 429
        response = SimpleNamespace(headers={"Retry-After": delay})

    def completion(**params):
        calls.append(params)
        raise RateLimitError(detail + " unit-test-secret")

    monkeypatch.setitem(sys.modules, "litellm", SimpleNamespace(completion=completion))
    log = scratch_path / "usage.jsonl"
    with pytest.raises(ProviderRateLimitError, match=match):
        LLMClient(log, max_attempts=3).ask("spec", "Return JSON.", {}, Output)
    assert waited == sleeps
    assert len(calls) == attempts
    assert calls[0]["max_completion_tokens"] == 1400
    assert calls[0]["reasoning_effort"] == "low"
    assert "unit-test-secret" not in log.read_text()
    assert all(json.loads(line)["http_status"] == 429 for line in log.read_text().splitlines())



def test_wait_is_extracted_from_groq_error_when_headers_missing():
    from factory.llm_client import retry_after_seconds

    exc = RuntimeError("Rate limit reached. Please try again in 4.244999999s. Need more tokens?")
    assert retry_after_seconds(exc) == pytest.approx(4.245)


def test_schema_retry_names_the_failed_field_without_exposing_the_value(scratch_path, monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY", "unit-test-secret")
    monkeypatch.delenv("FACTORY_MODEL", raising=False)
    monkeypatch.setattr("factory.llm_client.load_dotenv", lambda: None)
    calls = []

    def completion(**params):
        calls.append(params)
        answer = {"value": []} if len(calls) == 1 else {"value": "corrected"}
        return SimpleNamespace(choices=[SimpleNamespace(
            message=SimpleNamespace(content=json.dumps(answer)),
        )])

    monkeypatch.setitem(sys.modules, "litellm", SimpleNamespace(completion=completion))
    result = LLMClient(scratch_path / "usage.jsonl").ask("spec", "Return JSON.", {}, Output)
    assert result.value == "corrected"
    assert calls[0]["response_format"]["type"] == "json_schema"
    assert "value (string_type)" in calls[1]["messages"][-1]["content"]
