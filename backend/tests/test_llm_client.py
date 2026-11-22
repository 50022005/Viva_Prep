from types import SimpleNamespace

from app.config import settings
from app.llm.client import LLMClient, RateLimiter
from app.models import LLMCall


def test_pricing_calculation():
    cost = settings.compute_cost("openai/gpt-oss-120b", 1_000_000, 1_000_000)
    assert cost == 0.75

    cost_small = settings.compute_cost("qwen/qwen3.8-27b", 1_000_000, 1_000_000)
    assert cost_small == 4.8


def test_rate_limiter():
    limiter = RateLimiter(rpm_limit=10, concurrency=2)
    limiter.acquire()
    limiter.release()
    assert len(limiter.timestamps) == 1


def test_groq_sdk_uses_its_default_api_root():
    client = LLMClient(api_key="unit-test-key")

    assert str(client.client.base_url) == "https://api.groq.com"


def test_json_mode_does_not_conflict_with_tool_calls(monkeypatch):
    client = LLMClient(api_key="unit-test-key")
    tools = [{"type": "function", "function": {"name": "lookup", "parameters": {"type": "object"}}}]
    request = {}
    response = SimpleNamespace(
        choices=[SimpleNamespace(message=SimpleNamespace(content="{}", tool_calls=None))],
        usage=None,
    )
    client.client = SimpleNamespace(
        chat=SimpleNamespace(
            completions=SimpleNamespace(create=lambda **kwargs: request.update(kwargs) or response),
        ),
    )
    monkeypatch.setattr("app.llm.client.log_llm_call", lambda **kwargs: None)

    client.call_raw(
        messages=[{"role": "user", "content": "Return JSON or call a tool."}],
        purpose="question_gen",
        json_mode=True,
        tools=tools,
    )

    assert request["tools"] == tools
    assert "response_format" not in request

    tool_call = SimpleNamespace(
        id="call-1",
        type="function",
        function=SimpleNamespace(name="lookup", arguments='{"id":"unit-1"}'),
    )
    response.choices[0].message.tool_calls = [tool_call]
    result = client.call_raw(
        messages=[{"role": "user", "content": "Look up a unit."}],
        purpose="question_gen",
        tools=tools,
    )

    assert result["tool_calls"][0]["type"] == "function"


def test_rate_limit_failure_preserves_provider_error(monkeypatch):
    client = LLMClient(api_key="unit-test-key")
    attempts = []

    def fail_request(**kwargs):
        attempts.append(kwargs)
        raise RuntimeError("429 too many requests")

    client.client = SimpleNamespace(
        chat=SimpleNamespace(completions=SimpleNamespace(create=fail_request)),
    )
    monkeypatch.setattr("app.llm.client.log_llm_call", lambda **kwargs: None)
    monkeypatch.setattr("app.llm.client._global_rate_limiter.acquire", lambda: None)
    monkeypatch.setattr("app.llm.client._global_rate_limiter.release", lambda: None)
    monkeypatch.setattr("app.llm.client.time.sleep", lambda _: None)
    monkeypatch.setattr("app.llm.client.random.uniform", lambda *_: 0.0)

    try:
        client.call_raw(
            messages=[{"role": "user", "content": "Return JSON."}],
            purpose="test_rate_limit",
            json_mode=True,
        )
    except RuntimeError as exc:
        assert "429 too many requests" in str(exc)
    else:
        raise AssertionError("Expected the rate-limited request to fail.")

    assert len(attempts) == 3


def test_mock_llm_client(db_session):
    client = LLMClient(api_key="mock_key")
    res = client.call_raw(
        messages=[{"role": "user", "content": "Generate question"}],
        purpose="question_gen",
        prompt_version="v1",
        json_mode=True,
    )
    assert "content" in res
    assert res["input_tokens"] > 0
    assert res["latency_ms"] > 0

    # Verify call was logged into DB
    call = db_session.query(LLMCall).filter(LLMCall.purpose == "question_gen").first()
    assert call is not None
