# Audit 4: v2 Gemini layer, `.env` handling and real output quality

_Subagent audit, 2026-12-10. Made real Gemini calls (about 12) with the owner's `.env` key; the key was never printed. Raw outputs, without secrets: `experiments/data/friday_gemini_audit.json`._

## 1. Configuration
- `config.py:6` calls `load_dotenv()` **without override**, so an existing OS variable wins.
- `config.py:45` uses `GEMINI_API_KEY`, then falls back to `GOOGLE_API_KEY` (`clean_key` strips quotes and placeholders).
- `/api/llm/check` → `get_config(reload=True)` → `load_dotenv(override=True)` (config.py:37). So start-up and Re-check can use **different keys**.
- On the old laptop, `.env` had `GEMINI_API_KEY` (the one in use). A **different `GOOGLE_API_KEY` was also set in the Windows environment**. If the `.env` key were blank, v2 would silently use it and report "valid".
- `llm.check()` (`models.get`, uses no quota) returned ok for `gemini-3.1-flash-lite`. Newer models listed: gemini-3.5-flash-lite and 3.x-flash.
- Docker: `docker-compose.yml:30` passes `GEMINI_API_KEY`/`GEMINI_MODEL` but not `GOOGLE_API_KEY`. `.dockerignore` excludes `.env`, so Re-check can't see edits inside the container.
- Leak paths: none found (health/status show only provider, model, state and message; errors are mapped to safe text; tracing is off).
- Missing or invalid key → LLM switched off, extractive answers. Quota exhausted → 3 retries, then extractive plus a note.

## 2. Real runs (in-memory store; all took 1 attempt, no check problems, no fallback)

| # | Question | Time | Verdict |
|---|---|---|---|
| 1 | OPC 53 28-day strength | 1.7s | Correct (53; 27/37), good layout |
| 2 | Fe 500 vs Fe 500D | 4.3s | Correct; leaves out the TS 545 vs 565 figures |
| 3 | Selling cement without ISI | 2.6s | Correct "No", useful steps |
| 4 | Penalty under the BIS Act | 6.3s | **Wrong**: gives s.29(1)/(2) penalties. Selling without the mark falls under s.17 → s.29(3). The real figures (2 years / ≥ Rs 2 lakh, up to 10× value) weren't retrieved, because the "Key facts" chunk was split on ";" |
| 5 | Licence process | 9.8s | Correct (Rs 1,000 + Rs 7,000/man-day, manakonline); "Section 13" unexplained |
| 6 | IS 4031 setting time | 17.8s | Correct; IS 4031 Part 14 pulled in as noise |
| 7 | Hindi ISI + fine | 11.3s | Faithful, in Hindi; amount not retrieved; headings stay in English |
| 8 | Follow-up "what about 43 grade?" | 8.5s | Good rewrite; correct |
| 9 | LED bulbs (not in data) | 6.8s | Correctly says "couldn't find", but `no_context` never triggered and steel sources are shown |
| 10 | Fly ash in PPC | 7.5s | Correct (15–35%) |

Scope classifier: "pressure cooker genuine?" → IN_SCOPE (1.7s); "cricket poem" → OUT_OF_SCOPE (8.8s).

## 3. `check_answer` on real outputs
No false rejections, but it caught nothing, including the wrong penalty. Synthetic tests show false rejections for Devanagari digits and for "Rs 5,00,000" against "5 lakh".

## Problems
| Severity | Where | Problem |
|---|---|---|
| High | pipeline.py:141-159, chunking.py:8 | The s.29(3) penalty text is never retrieved; key-facts lists are split on ";" |
| High | rag.py:34-36 | The prompt doesn't require a figure to belong to the exact rule asked about |
| Med | config.py:6 vs :37 | Start-up and Re-check load `.env` differently |
| Med | config.py:45 | Silent `GOOGLE_API_KEY` fallback |
| Med | llm.py:42-53 | 30s × 3 attempts, and generation can run twice, so minutes worst case |
| Med | guardrails.py:129 | Devanagari / lakh false rejections |
| Low | llm.py:93 | `finish_reason` ignored, so cut-off answers pass as complete |
| Low | pipeline.py:163 | The floor didn't stop the LED question |
| Low | docker-compose.yml:30 | `GOOGLE_API_KEY` not passed to the container |
| Low | rag.py:49-61 | Headings not translated |
