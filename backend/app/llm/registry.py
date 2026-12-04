"""Prompt and model registry for reproducible evaluations and stored questions."""

from app.config import settings

PROMPTS = {
    "question_gen": "v2",
    "assess_answer": "v2",
    "assess_holistic": "v2",
    "followup_gen": "v2",
    "holistic": "v2",
    "report_claim_extraction": "v1",
    "revision_plan": "v1",
}

MODELS = {
    "question_gen": settings.LLM_MODEL,
    "assess_answer": settings.LLM_MODEL,
    "assess_holistic": settings.LLM_MODEL,
    "followup_gen": settings.LLM_MODEL,
    "holistic": settings.LLM_MODEL,
    "comparison": settings.LLM_MODEL_SMALL,
    "embedding": settings.EMBEDDING_MODEL,
    "report_claim_extraction": settings.LLM_MODEL,
    "revision_plan": settings.LLM_MODEL,
}


def registry_snapshot() -> dict[str, dict[str, str | None]]:
    return {purpose: {"model": model, "prompt_version": PROMPTS.get(purpose)} for purpose, model in MODELS.items()}
