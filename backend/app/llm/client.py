import hashlib
import json
import logging
import random
import threading
import time
import uuid
from pathlib import Path
from typing import Any, Dict, List, Optional, Type, TypeVar

from pydantic import BaseModel, ValidationError

from app.config import settings
from app.llm.logging import log_llm_call

logger = logging.getLogger("vivaprep.llm")

T = TypeVar("T", bound=BaseModel)


class RateLimiter:
    """Thread-safe rate limiter and concurrency controller for Groq API."""

    def __init__(self, rpm_limit: int = 30, concurrency: int = 4):
        self.rpm_limit = rpm_limit
        self.concurrency = concurrency
        self.semaphore = threading.BoundedSemaphore(value=max(1, concurrency))
        self.timestamps: List[float] = []
        self.lock = threading.Lock()

    def acquire(self):
        self.semaphore.acquire()
        with self.lock:
            now = time.time()
            # Retain only timestamps from the last 60 seconds
            self.timestamps = [t for t in self.timestamps if now - t < 60.0]
            if len(self.timestamps) >= self.rpm_limit:
                sleep_time = 60.0 - (now - self.timestamps[0]) + 0.1
                if sleep_time > 0:
                    time.sleep(sleep_time)
            self.timestamps.append(time.time())

    def release(self):
        self.semaphore.release()


_global_rate_limiter = RateLimiter(rpm_limit=settings.GROQ_RPM_LIMIT, concurrency=settings.GROQ_CONCURRENCY)


class ResponseCache:
    """On-disk JSON response cache for evaluation reproducibility."""

    def __init__(self, cache_dir: str = settings.RESPONSE_CACHE_DIR):
        self.cache_dir = Path(cache_dir)
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        self.lock = threading.Lock()

    def _get_key(
        self,
        model: str,
        prompt_version: str,
        messages: List[Dict[str, Any]],
        params: Dict[str, Any],
    ) -> str:
        payload = json.dumps(
            {
                "model": model,
                "prompt_version": prompt_version,
                "messages": messages,
                "params": params,
            },
            sort_keys=True,
        )
        return hashlib.sha256(payload.encode("utf-8")).hexdigest()

    def get(
        self,
        model: str,
        prompt_version: str,
        messages: List[Dict[str, Any]],
        params: Dict[str, Any],
    ) -> Optional[Dict[str, Any]]:
        key = self._get_key(model, prompt_version, messages, params)
        file_path = self.cache_dir / f"{key}.json"
        if file_path.exists():
            try:
                with open(file_path, "r", encoding="utf-8") as f:
                    return json.load(f)
            except Exception as e:
                logger.warning(f"Error reading cache file {file_path}: {e}")
        return None

    def set(
        self,
        model: str,
        prompt_version: str,
        messages: List[Dict[str, Any]],
        params: Dict[str, Any],
        response: Dict[str, Any],
    ):
        key = self._get_key(model, prompt_version, messages, params)
        file_path = self.cache_dir / f"{key}.json"
        with self.lock:
            try:
                with open(file_path, "w", encoding="utf-8") as f:
                    json.dump(response, f, indent=2)
            except Exception as e:
                logger.warning(f"Error writing cache file {file_path}: {e}")


_response_cache = ResponseCache()


class LLMClient:
    """
    Main LLM client abstraction supporting:
    - Provider configuration (Groq / Mock)
    - Rate limiting & concurrency caps
    - Exponential backoff with jitter on 429
    - Pydantic structured output validation with 1-retry fallback
    - Response caching in eval mode
    - Mandatory call logging into DB
    """

    def __init__(
        self,
        provider: Optional[str] = None,
        model: Optional[str] = None,
        api_key: Optional[str] = None,
        use_cache: bool = False,
    ):
        self.provider = provider or settings.LLM_PROVIDER
        self.model = model or settings.LLM_MODEL
        self.api_key = api_key or settings.GROQ_API_KEY
        self.use_cache = use_cache and settings.RESPONSE_CACHE_ENABLED
        self.client: Any = None
        self._init_sdk_client()

    def _init_sdk_client(self):
        if self.provider == "groq" and self.api_key:
            try:
                from groq import Groq

                self.client = Groq(api_key=self.api_key, timeout=settings.GROQ_TIMEOUT_SECONDS, max_retries=0)
            except Exception:
                try:
                    from openai import OpenAI

                    self.client = OpenAI(
                        api_key=self.api_key,
                        base_url=settings.GROQ_BASE_URL,
                        timeout=settings.GROQ_TIMEOUT_SECONDS,
                        max_retries=0,
                    )
                except Exception:
                    self.client = None
        else:
            self.client = None

    def call_raw(
        self,
        messages: List[Dict[str, Any]],
        purpose: str,
        prompt_version: str = "v1",
        model: Optional[str] = None,
        temperature: float = 0.2,
        json_mode: bool = False,
        tools: Optional[List[Dict[str, Any]]] = None,
        production: bool = True,
        session_id: Optional[str] = None,
        fallback: bool = False,
    ) -> Dict[str, Any]:
        """
        Execute raw LLM chat completion with rate limiting, logging, and backoff.
        """
        active_model = model or self.model
        trace_id = str(uuid.uuid4())
        params = {"temperature": temperature, "json_mode": json_mode, "tools": tools}

        # Check response cache if permitted (NEVER in production viva sessions)
        if not production and self.use_cache:
            cached = _response_cache.get(active_model, prompt_version, messages, params)
            if cached is not None:
                logger.info(f"LLM cache hit for {purpose} [{prompt_version}]")
                return cached

        # Check if running mock mode (e.g. CI or unit tests without API key)
        if not self.api_key or self.api_key.startswith("mock_") or self.client is None:
            return self._mock_call(
                messages, purpose, prompt_version, active_model, json_mode, trace_id, session_id, fallback
            )

        max_retries = 3
        backoff = 2.0

        for attempt in range(max_retries):
            _global_rate_limiter.acquire()
            start_time = time.time()
            try:
                extra_args = {}
                if json_mode and not tools:
                    extra_args["response_format"] = {"type": "json_object"}
                if tools:
                    extra_args["tools"] = tools

                response = self.client.chat.completions.create(
                    model=active_model,
                    messages=messages,
                    temperature=temperature,
                    **extra_args,
                )
                latency_ms = (time.time() - start_time) * 1000.0

                usage = getattr(response, "usage", None)
                in_tokens = getattr(usage, "prompt_tokens", 0) if usage else 0
                out_tokens = getattr(usage, "completion_tokens", 0) if usage else 0

                content = response.choices[0].message.content or ""
                tool_calls = getattr(response.choices[0].message, "tool_calls", None)

                # Log call
                log_llm_call(
                    purpose=purpose,
                    provider=self.provider,
                    model=active_model,
                    prompt_version=prompt_version,
                    input_tokens=in_tokens,
                    output_tokens=out_tokens,
                    latency_ms=latency_ms,
                    trace_id=trace_id,
                    session_id=session_id,
                    fallback=fallback,
                )

                result = {
                    "content": content,
                    "tool_calls": [
                        {
                            "id": tc.id,
                            "type": getattr(tc, "type", "function"),
                            "function": {
                                "name": tc.function.name,
                                "arguments": tc.function.arguments,
                            },
                        }
                        for tc in (tool_calls or [])
                    ],
                    "input_tokens": in_tokens,
                    "output_tokens": out_tokens,
                    "latency_ms": latency_ms,
                    "model": active_model,
                }

                if not production and self.use_cache:
                    _response_cache.set(active_model, prompt_version, messages, params, result)

                return result

            except Exception as e:
                latency_ms = (time.time() - start_time) * 1000.0
                err_str = str(e)
                log_llm_call(
                    purpose=purpose,
                    provider=self.provider,
                    model=active_model,
                    prompt_version=prompt_version,
                    input_tokens=0,
                    output_tokens=0,
                    latency_ms=latency_ms,
                    error=err_str,
                    trace_id=trace_id,
                    session_id=session_id,
                    fallback=fallback,
                )

                # Check for 429 rate limit or retry-after
                if "429" in err_str or "rate limit" in err_str.lower():
                    if attempt == max_retries - 1:
                        raise RuntimeError(f"LLM call failed after {max_retries} attempts: {e}") from e
                    sleep_time = backoff + random.uniform(0.5, 1.5)
                    logger.warning(f"Groq 429 Rate Limit encountered. Retrying in {sleep_time:.1f}s...")
                    time.sleep(sleep_time)
                    backoff *= 2.0
                elif attempt < max_retries - 1:
                    time.sleep(backoff)
                    backoff *= 1.5
                else:
                    raise RuntimeError(f"LLM call failed after {max_retries} attempts: {e}") from e
            finally:
                _global_rate_limiter.release()

        raise RuntimeError("LLM call failed.")

    def call_structured(
        self,
        messages: List[Dict[str, Any]],
        schema: Type[T],
        purpose: str,
        prompt_version: str = "v1",
        model: Optional[str] = None,
        production: bool = True,
    ) -> T:
        """
        Call LLM expecting structured JSON corresponding to Pydantic schema T.
        Includes 1-retry fallback with validation error injection.
        """
        raw_res = self.call_raw(
            messages=messages,
            purpose=purpose,
            prompt_version=prompt_version,
            model=model,
            json_mode=True,
            production=production,
        )
        content = raw_res["content"]

        try:
            data = json.loads(content)
            return schema.model_validate(data)
        except (json.JSONDecodeError, ValidationError) as val_err:
            logger.warning(f"Pydantic validation failed for {schema.__name__}: {val_err}. Retrying once...")
            # Retry once with error feedback
            retry_messages = list(messages) + [
                {"role": "assistant", "content": content},
                {
                    "role": "user",
                    "content": f"Your output violated the required JSON schema: {str(val_err)}. "
                    f"Please output ONLY valid JSON matching schema:\n{json.dumps(schema.model_json_schema())}",
                },
            ]
            raw_retry = self.call_raw(
                messages=retry_messages,
                purpose=f"{purpose}_retry",
                prompt_version=prompt_version,
                model=model,
                json_mode=True,
                production=production,
            )
            try:
                data = json.loads(raw_retry["content"])
                return schema.model_validate(data)
            except Exception as final_err:
                logger.error(f"Structured validation retry failed: {final_err}")
                raise

    def _mock_call(
        self,
        messages: List[Dict[str, str]],
        purpose: str,
        prompt_version: str,
        model: str,
        json_mode: bool,
        trace_id: Optional[str] = None,
        session_id: Optional[str] = None,
        fallback: bool = False,
    ) -> Dict[str, Any]:
        """Hermetic deterministic mock response for testing/CI when GROQ_API_KEY is not set."""
        latency_ms = 12.0
        log_llm_call(
            purpose=purpose,
            provider="mock",
            model=model,
            prompt_version=prompt_version,
            input_tokens=150,
            output_tokens=80,
            latency_ms=latency_ms,
            trace_id=trace_id,
            session_id=session_id,
            fallback=fallback,
        )

        # Context-aware mock payloads
        if "question_gen" in purpose:
            mock_obj = {
                "category": "code_understanding",
                "difficulty": "intermediate",
                "question": "How does the ingestion parser resolve call graph edges between modules?",
                "evidence_unit_ids": ["mock-unit-1"],
                "report_chunk_ids": [],
                "key_points": [
                    {"id": "kp1", "statement": "Parses module AST using visitor pattern"},
                    {"id": "kp2", "statement": "Extracts call identifiers and imports map"},
                    {"id": "kp3", "statement": "Resolves destination unit if local to project"},
                ],
                "rationale": "Checks student understanding of syntax-aware AST indexing.",
            }
        elif "assess" in purpose:
            mock_obj = {
                "key_point_marks": [
                    {
                        "id": "kp1",
                        "status": "covered",
                        "quote_from_answer": "visitor pattern",
                        "evidence_ref": "ingest/parser.py:10-20",
                    },
                    {
                        "id": "kp2",
                        "status": "covered",
                        "quote_from_answer": "imports map",
                        "evidence_ref": "ingest/parser.py:25-35",
                    },
                    {
                        "id": "kp3",
                        "status": "partial",
                        "quote_from_answer": None,
                        "evidence_ref": "ingest/callgraph.py:15-30",
                    },
                ],
                "model_outcome": "correct_complete",
                "misconception": False,
                "feedback": {
                    "summary": "Good coverage of AST visitor and import maps.",
                    "missed_aspects": ["Could clarify destination unit edge creation."],
                },
            }
        elif purpose == "revision_plan":
            payload = json.loads(messages[-1]["content"])
            mock_obj = {
                "items": [
                    {
                        "unit_id": item["unit_id"],
                        "explanation": (
                            f"Prioritize {item['qualified_name']} because its recorded average score is "
                            f"{item['average_score']:.0%} across {item['attempts']} attempt(s)."
                        ),
                        "evidence_refs": [item["reference"]],
                    }
                    for item in payload["items"]
                ]
            }
        else:
            mock_obj = {"status": "ok", "message": "Mock completion response"}

        content = json.dumps(mock_obj) if json_mode else "Mock plain text response."
        return {
            "content": content,
            "tool_calls": [],
            "input_tokens": 150,
            "output_tokens": 80,
            "latency_ms": latency_ms,
            "model": model,
        }
