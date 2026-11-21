from app.config import settings
from app.llm.client import LLMClient, RateLimiter
from app.models import LLMCall


def test_pricing_calculation():
    # llama-3.3-70b-versatile: 0.59 / M in, 0.79 / M out
    cost = settings.compute_cost("llama-3.3-70b-versatile", 1_000_000, 1_000_000)
    assert cost == 1.38

    # llama-3.1-8b-instant: 0.05 / M in, 0.08 / M out
    cost_small = settings.compute_cost("llama-3.1-8b-instant", 1_000_000, 1_000_000)
    assert cost_small == 0.13


def test_rate_limiter():
    limiter = RateLimiter(rpm_limit=10, concurrency=2)
    limiter.acquire()
    limiter.release()
    assert len(limiter.timestamps) == 1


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
