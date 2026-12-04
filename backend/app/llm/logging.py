import logging
import uuid
from contextvars import ContextVar
from datetime import datetime
from typing import Optional

from app.config import settings
from app.db import SessionLocal
from app.models import LLMCall

logger = logging.getLogger("vivaprep.llm")
current_session_id: ContextVar[Optional[str]] = ContextVar("vivaprep_session_id", default=None)


def log_llm_call(
    purpose: str,
    provider: str,
    model: str,
    prompt_version: str,
    input_tokens: int,
    output_tokens: int,
    latency_ms: float,
    error: Optional[str] = None,
    trace_id: Optional[str] = None,
    session_id: Optional[str] = None,
    fallback: bool = False,
    db_session=None,
) -> LLMCall:
    """
    Log an LLM invocation to database table `llm_call`.
    Computes equivalent cost using published token pricing table.
    """
    cost_usd = settings.compute_cost(model, input_tokens, output_tokens)

    call_record = LLMCall(
        id=str(uuid.uuid4()),
        trace_id=trace_id or str(uuid.uuid4()),
        session_id=session_id or current_session_id.get(),
        purpose=purpose,
        provider=provider,
        model=model,
        prompt_version=prompt_version,
        input_tokens=input_tokens,
        output_tokens=output_tokens,
        latency_ms=latency_ms,
        cost_usd=cost_usd,
        error=error[:1000] if error else None,
        fallback=1 if fallback else 0,
        created_at=datetime.utcnow(),
    )

    should_close = False
    if db_session is None:
        db_session = SessionLocal()
        should_close = True

    try:
        db_session.add(call_record)
        db_session.commit()
    except Exception as e:
        logger.warning(f"Failed to record LLMCall to database: {e}")
        try:
            db_session.rollback()
        except Exception:
            pass
    finally:
        if should_close:
            db_session.close()

    logger.info(
        f"LLM Call [{purpose}] | Model: {model} | Tokens: in={input_tokens}, out={output_tokens} | "
        f"Latency: {latency_ms:.1f}ms | Cost: ${cost_usd:.6f} | Error: {bool(error)}"
    )
    return call_record
