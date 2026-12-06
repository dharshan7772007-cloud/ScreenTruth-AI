# Technical Documentation — ScreenTruth AI

## 1. End-to-End Technical Workflow

ScreenTruth AI separates **stimulus generation** (Module 1 / Testing Studio), **blind vision inference** (Gemini Vision), **deterministic verification**, and **analytics / real-world QA**:

```
Screenshot Input (Playwright Synthetic PNG OR User Upload PNG/JPG/WEBP)
   │
   ▼  (PNG/JPEG/WEBP bytes + Visual Question ONLY — zero ground truth)
Gemini Vision Analysis (`google-genai`, `VisionAnswerSchema`, `temperature=0.0`)
   │
   ▼  (Structured JSON verdict/answer/evidence OR classified API/system error)
Independent Ground-Truth Verification (`evaluation/answer_checker.py` or `real_screenshot.py`)
   │
   ▼
Accuracy & Blind-Spot Report (`evaluation/metrics.py`, `blind_spot.py`, `report.py`)
```

1. **Testing Studio (`generator/`)** renders synthetic screenshots with controlled bugs and stores independent ground-truth specs under `data/tasks/`.
2. **Real Screenshot QA (`evaluation/real_screenshot.py`)** accepts user-uploaded real screenshots and stores them separately under `data/real_screenshots/` and `reports/real_tests/`.

---

## 2. Screenshot Generation and Defect Injection

Implemented across `generator/templates.py`, `generator/defects.py`, `generator/screenshot.py`, and `generator/benchmark.py`:

- **Templates (`TEMPLATES`):**
  1. `ecommerce_product`: Product gallery, title/subtitle, unit price, quantity, order subtotal, stock badge, inventory count, and primary checkout CTA.
  2. `analytics_dashboard`: Header action bar, KPI cards (`Total Monthly Revenue`, attribution ledger), uptime metrics, and service cluster telemetry table.
  3. `hotel_booking`: Property header & location subtitle, availability indicator, room breakdown, taxes/fees, stay total, and reservation CTA.
- **Defect Categories (`DEFECT_TYPES`):**
  1. `missing_element`: Removes a critical interactive control (e.g., `Add to Cart`, `Export Report`, `Reserve Now`) while keeping realistic surrounding distractors/secondary buttons.
  2. `incorrect_information`: Introduces arithmetic/value discrepancies between displayed subtotals/KPIs and their underlying line items or ledger totals.
  3. `overlapping_text`: Shifts typography/positioning so labels and values or titles and pricing collide visibly.
  4. `incorrect_status`: Creates a semantic contradiction between a status badge (e.g., `Out of Stock`, `System Offline`, `Sold Out`) and healthy on-page inventory/telemetry/room counts.
- **Difficulty Tiers & Visual Variations (`DIFFICULTY_LEVELS`):**
  - `infer_difficulty_from_seed(seed)` maps benchmark seeds `(100, 200, 300, 400, 500)` across `easy`, `medium`, and `hard` tiers (`12` easy, `24` medium, `24` hard in `data/benchmark_manifest.json`).
  - Harder tiers introduce controlled variations such as low-contrast labels, dense repositioned layouts, distractor actions, and smaller/subtle deltas rather than unrealistic noise.
- **Playwright Chromium Rendering (`render_html_to_png`):**
  - Renders full-page `1280×860` desktop viewports via headless Chromium inside a dedicated `ThreadPoolExecutor(max_workers=1)` worker so Playwright's sync API never collides with Streamlit's asyncio event loop.
  - Verifies generated PNGs are non-empty and decodable via `PIL.Image.verify()`.

---

## 3. Independent Ground-Truth Design

Every synthetic task file (`data/tasks/<task_id>.json`) stores:
- `task_id`, `template_name`, `defect_type`, `difficulty`, `layout_variant`, `visual_variations`, `random_seed`
- `question` (inspection prompt shown to Gemini)
- `screenshot_path`
- **Isolated ground truth** (never sent to Gemini): `expected_answer`, `affected_element`, `correct_value`, `displayed_value`.

`generate_benchmark_suite()` generates the 60-case suite (`3 templates × 4 defects × 5 seeds = 60` tasks) with `overwrite=False` so previously generated tasks and reports are preserved intact, and records the authoritative task list in `data/benchmark_manifest.json`.

---

## 4. Gemini Vision Evaluation

Implemented in `evaluation/gemini_evaluator.py`:

- **Configuration:** `load_gemini_config()` and `get_gemini_config_status()` load `GEMINI_API_KEY` and `GEMINI_MODEL` cleanly using `python-dotenv` without ever exposing API keys in UI telemetry.
- **Strict Prompt Isolation:** `build_evaluation_prompt(question: str)` accepts **only** the inspection question string. `evaluate_task(task, ...)` extracts only `task["question"]` and `task["screenshot_path"]` to forward to `evaluate_screenshot()`.
- **Multi-Format Image Loading:** `load_image_bytes_and_mime()` validates `PNG`, `JPEG`, and `WEBP` bytes via Pillow and passes the detected MIME type (`image/png`, `image/jpeg`, `image/webp`) to `google.genai.types.Part.from_bytes`.
- **Structured Response Parsing:** Requests `response_mime_type="application/json"` with Pydantic `VisionAnswerSchema` (`verdict` in `{"yes", "no", "open", "uncertain"}`, `answer`, `observed_evidence`) at `temperature=0.0`. `_parse_gemini_response()` provides fenced JSON and regex fallback parsing if a response is wrapped in markdown fences.
- **Deprecated Model Fallback & Honest Reporting:** If a configured model returns HTTP `404 NOT_FOUND` / unavailable (`gemini-2.5-flash` during our live run), `_extract_recommended_fallback_model()` resolves the fallback (`gemini-3.5-flash-lite`) and records both `requested_model`, `model_name` (actual model used), and `fallback_used: true` inside `model_output`.
- **Calibrated Confidence:** `_extract_api_confidence()` computes `exp(avg_logprobs)` **only** when API candidates expose numeric `avg_logprobs`; otherwise it explicitly records `confidence=None` and `confidence_source="unavailable"`.

---

## 5. Answer Verification and Metrics

Implemented in `evaluation/answer_checker.py`, `evaluation/metrics.py`, `evaluation/blind_spot.py`, and `evaluation/report.py`:

### Five Verification Verdicts (`check_answer`)
| Verdict | Meaning | Included in Model Accuracy Denominator? |
| --- | --- | --- |
| `CORRECT` | Expected polarity/grounding + required element, numeric, or status evidence matched without hedging | Yes (numerator & denominator) |
| `INCORRECT` | Explicit visual hallucination, polarity contradiction, missed overlap/status contradiction, or wrong cited numbers | Yes (denominator only) |
| `AMBIGUOUS` | Answered call lacking clear required grounding (e.g., missed target button name or hedged language) | Yes (counted as **not correct** in denominator) |
| `API_ERROR` | Remote Gemini API HTTP `429`/`500`/`502`/`503`/`504`, timeout, or network failure | **No** (excluded from model accuracy) |
| `SYSTEM_ERROR` | Local configuration or missing/corrupt input file error | **No** (excluded from model accuracy) |

### Three Separated Measurements (`compute_metrics`)
1. **Benchmark Completion Rate:** `answered_cases / total_tasks` (where `answered_cases = total_tasks - (api_error_count + system_error_count)`).
2. **Model Answer Accuracy:** `correct_count / answered_cases` (with `AMBIGUOUS` counted as not correct).
3. **API / System Error Rate:** `error_count / total_tasks`.

Breakdowns are computed overall, by defect category, by website template, by difficulty tier, and as a `Template × Defect` matrix. `analyze_blind_spots()` ranks observed weaknesses strictly from answered non-passing cases and states `"No errors observed in this test set"` if failures are zero.

---

## 6. Real Screenshot QA Workflow

Implemented in `evaluation/real_screenshot.py` and rendered in Tab 3 (`Real Screenshot QA`):

1. `save_uploaded_real_screenshot()` validates image headers via Pillow and stores uploaded `PNG`/`JPG`/`WEBP` files with sanitized unique names in `data/real_screenshots/` (separate from `data/tasks/`).
2. `create_real_test_task()` builds a `source_type="real_screenshot"` record preserving optional app/page labels, visual question, and optional ground-truth fields.
3. `evaluate_real_screenshot()` calls `evaluate_task()` (sending only image + question) and routes the response through `verify_real_screenshot_answer()`:
   - **No expected answer supplied:** Classifies as `UNGRADED` (`is_correct=None`, `score=None`) while recording Gemini's answer and observed evidence (or `API_ERROR`/`SYSTEM_ERROR` on failure).
   - **Structured defect + detail fields supplied:** Delegates directly to `check_answer()`.
   - **Custom expected answer supplied:** Verifies yes/no polarity, extracted numbers (`extract_numeric_values`), and key term recall.
4. `save_real_test_record()` persists each run individually in `reports/real_tests/`, with JSON, Markdown (`render_real_test_markdown`), and CSV (`render_real_test_csv`) exports.

---

## 7. Error Handling and Retry Logic

- **Error Classification (`classify_error_category`):** Inspects exception types (`GeminiAPIError`, `GeminiConfigError`, `FileNotFoundError`) and error messages (`429`, `500`, `502`, `503`, `504`, `RESOURCE_EXHAUSTED`, `UNAVAILABLE`, `timeout`, `connection`, `network`) to separate `api_error` from `system_error`.
- **Transient Exponential Backoff (`_extract_transient_retry_delay`):**
  - Retries `500`/`502`/`503`/`504`, timeouts, and network errors up to `max_retries` (default `4`) using `min(max_delay_s, base_delay_s * (2 ** retry_attempt_index))`.
  - Honors server-provided `retryDelay` / `"retry in Xs"` durations on `429 RESOURCE_EXHAUSTED` (unless daily quota is exhausted).
  - If retries are exhausted, `evaluate_task(..., catch_errors=True)` captures `status="error"` and `check_answer` maps it to `API_ERROR` / `SYSTEM_ERROR`—guaranteed never to become `INCORRECT`.
- **Selective Report Retry (`retry_errored_records_in_report`):** Retries **only** `API_ERROR` / `SYSTEM_ERROR` items from an earlier report while preserving all previously answered records untouched, producing a versioned report (e.g., `benchmark_60_report_v2_20261206T094459Z.*`).
