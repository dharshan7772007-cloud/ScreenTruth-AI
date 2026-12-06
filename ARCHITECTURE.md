# System Architecture — ScreenTruth AI

## 1. High-Level System Architecture

```mermaid
flowchart LR
    subgraph UI["Streamlit SaaS Interface (app.py + ui_theme.py)"]
        M1["Tab 1: Testing Studio"]
        M2["Tab 2: Benchmark Dashboard"]
        M3["Tab 3: Real Screenshot QA"]
    end

    subgraph GEN["Module 1: Synthetic Generator (generator/)"]
        T["templates.py<br/>(3 HTML/CSS Templates)"]
        D["defects.py<br/>(4 Defect Injectors + Specs)"]
        S["screenshot.py<br/>(Playwright Chromium Renderer)"]
        B["benchmark.py<br/>(60-Case Manifest Planner)"]
    end

    subgraph EVAL["Module 2 & 3: Evaluation Engine (evaluation/)"]
        GE["gemini_evaluator.py<br/>(google-genai Vision Client)"]
        AC["answer_checker.py<br/>(Deterministic Verifier)"]
        RS["real_screenshot.py<br/>(Real Upload & Grading Pipeline)"]
        MT["metrics.py & blind_spot.py<br/>(KPI & Weakness Analytics)"]
        RP["report.py<br/>(JSON / MD / CSV & Selective Retry)"]
    end

    subgraph DATA["Isolated Storage"]
        DT[("data/tasks/*.png & .json<br/>+ benchmark_manifest.json")]
        DR[("reports/*.json|md|csv")]
        DRS[("data/real_screenshots/")]
        DRT[("reports/real_tests/")]
    end

    M1 --> B --> S
    T --> S
    D --> S
    S --> DT

    M2 --> DT
    DT -- "PNG + question ONLY" --> GE
    DT -- "expected_answer + element/values" --> AC
    GE --> AC --> MT --> RP --> DR

    M3 --> RS
    RS -- "Image + question ONLY" --> GE
    RS --> DRS
    RS --> DRT
```

---

## 2. Module Responsibilities

| File / Package | Responsibility |
| --- | --- |
| `app.py` | Streamlit application entry point, state coordination, and the 3 isolated workflows (`Testing Studio`, `Benchmark Dashboard`, `Real Screenshot QA`). |
| `ui_theme.py` | Graphite Black + Electric Orange CSS layer, branded sidebar, top shell header, workflow pipeline diagram, KPI/info cards, verdict badges, and Altair bar chart builder. |
| `.streamlit/config.toml` | Native dark Streamlit theme configuration (`#09090b` background, `#121216` surface, `#ff5a1f` primary accent). |
| `generator/templates.py` | Parametric HTML/CSS templates (`ecommerce_product`, `analytics_dashboard`, `hotel_booking`) with seeded product/metric/booking variants and difficulty-aware layout shifts. |
| `generator/defects.py` | Controlled defect injection (`missing_element`, `incorrect_information`, `overlapping_text`, `incorrect_status`) plus authoritative ground-truth generation. |
| `generator/screenshot.py` | Headless Playwright Chromium renderer running in a worker thread, plus Pillow PNG validation and task JSON persistence. |
| `generator/benchmark.py` | Deterministic 60-case benchmark planner (`3 × 4 × 5` seeds `[100, 200, 300, 400, 500]`) and manifest loader (`data/benchmark_manifest.json`). |
| `evaluation/gemini_evaluator.py` | `google-genai` Vision client wrapper, PNG/JPEG/WEBP loader & MIME detector, Pydantic schema enforcement, deprecated 404 model fallback, and exponential backoff retries. |
| `evaluation/answer_checker.py` | Rule-based verifier classifying answered responses (`CORRECT`, `INCORRECT`, `AMBIGUOUS`) and failures (`API_ERROR`, `SYSTEM_ERROR`). |
| `evaluation/metrics.py` | Computes three independent measurements (completion rate, model accuracy among answered cases, API/system error rate) and breakdowns across defect, template, difficulty, and matrix cells. |
| `evaluation/blind_spot.py` | Ranks observed failures across categories/difficulties/templates cleanly excluding operational errors. |
| `evaluation/report.py` | Builds structured JSON/Markdown/CSV reports, manages `reports/` archives, and implements `retry_errored_records_in_report()`. |
| `evaluation/real_screenshot.py` | Validates and stores uploaded real screenshots in `data/real_screenshots/`, runs Gemini Vision without ground truth, supports `UNGRADED` and optional ground-truth grading, and persists records under `reports/real_tests/`. |
| `tests/test_evaluation.py` | Automated `pytest` suite (`28` tests) verifying prompt isolation, retry/backoff behavior, error-to-verdict mapping, metrics, chart axes, Streamlit `AppTest` UI, and real screenshot workflows. |

---

## 3. Data Flow Separation (Synthetic vs Real QA)

ScreenTruth AI enforces **physical directory separation** between synthetic benchmarking and real user uploads:
- **Synthetic tasks & ground truth:** `data/tasks/*.png`, `data/tasks/*.json`, and `data/benchmark_manifest.json`.
- **Synthetic benchmark reports:** top-level `reports/*.json`, `.md`, `.csv` (listed non-recursively by `list_saved_reports()`).
- **Real uploaded screenshots:** `data/real_screenshots/*`.
- **Real screenshot QA reports:** `reports/real_tests/*.json` (listed exclusively by `list_saved_real_tests()`).

Neither workflow reads from or writes into the other's directories.

---

## 4. How Ground Truth Is Protected from the Vision Model

Preventing label leakage is enforced at multiple architectural boundaries:

1. **Function Signature Boundary (`build_evaluation_prompt`):**
   `build_evaluation_prompt(question: str) -> str` in `evaluation/gemini_evaluator.py` takes **only** `question`. Ground-truth fields (`expected_answer`, `affected_element`, `correct_value`, `displayed_value`) do not exist in its parameters or scope.
2. **Inference Transport Boundary (`evaluate_screenshot` & `evaluate_task`):**
   `evaluate_screenshot(screenshot_path, question, ...)` sends strictly `[prompt, image_part]` to `client.models.generate_content()`. When evaluating a full task dictionary, `evaluate_task()` extracts only `task["question"]` and `task["screenshot_path"]` before calling `evaluate_screenshot()`, then re-attaches ground-truth fields to the returned local record only *after* inference finishes.
3. **Local-Only Verification (`answer_checker.py` & `real_screenshot.py`):**
   `check_answer()` and `verify_real_screenshot_answer()` execute strictly offline in Python after Gemini returns its structured JSON response.
4. **Automated Regression Proof:**
   `tests/test_evaluation.py` (`test_ground_truth_is_never_sent_to_gemini` and `test_real_screenshot_evaluation_ungraded_ground_truth_and_api_error`) inject canary sentinel strings inside `expected_answer`, `affected_element`, `correct_value`, and `displayed_value`, capture the exact `contents` sent to the mocked Gemini SDK client, and assert zero sentinel tokens ever appear in the outbound prompt.
