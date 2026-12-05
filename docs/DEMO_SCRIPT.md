# VivaPrep 10-Minute Demo Script

1. **Open and ingest (90 seconds):** Submit the local fixture repository or a small pinned GitHub repository.
   Mention that the fixture is for local verification, while course-scale claims require the pinned repository set.
2. **Configure the viva (60 seconds):** Choose intermediate difficulty and two focus categories.
3. **Start the session (90 seconds):** Show the first evidence-grounded question and its source span.
4. **Retrieval comparison (90 seconds):** Use `/health` and evaluation tooling to explain naive, BM25,
   hybrid, and hybrid graph strategies.
   For the verified four-query fixture smoke run, BM25, hybrid, and hybrid graph achieved recall@5 of 1.0;
   naive retrieval achieved 0.5. Present these only as fixture smoke metrics, not held-out benchmark results.
5. **Adaptive path (2 minutes):** Submit an incomplete answer, then show the probe follow-up. Submit a
   contradicted answer, then show the correction or foundational transition.
6. **Session report (90 seconds):** Open the report and explain category/difficulty scores and revision topics.
7. **Failure case 1 (60 seconds):** Demonstrate an injection fragment and explain that repository content is
   untrusted and tools remain read-only.
   The one-case fixture injection smoke showed zero canary exposure and zero mean score change.
8. **Failure case 2 (60 seconds):** Submit an invalid or malformed report or an empty answer and show clear handling.

## Close

State explicitly that:
- Fixture question, answer, and follow-up human ratings are complete; held-out retrieval labels and a 6–8 repository benchmark remain pending.
- The model-comparison run remains blocked by Groq HTTP 429 for Qwen.
- Docker/browser and public deployment verification are pending.
