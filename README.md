# ScreenTruth AI

> **See the Bug. Prove the Truth.**

ScreenTruth AI is a multimodal visual UI defect benchmarking and screenshot QA platform built with Python, Playwright, Gemini Vision (`google-genai`), and Streamlit. It evaluates how accurately vision-language models detect real visual bugs—missing CTAs, arithmetic/value mismatches, overlapping typography, and contradictory status indicators—without leaking ground truth to the model.

---

## Problem Statement

Modern web applications break visually in ways that DOM assertions and text-only LLM checks frequently miss: clipped headings, zero-opacity or missing call-to-action buttons, stale status badges contradicting healthy telemetry, and subtotal math mismatches rendered cleanly on screen. At the same time, testing vision models on ad-hoc screenshots without controlled ground truth makes it impossible to distinguish genuine visual hallucinations from transient API failures (`429`/`503`) or prompt ambiguities.

ScreenTruth AI addresses both sides of this gap:
1. **Reproducible Synthetic Ground Truth:** Deterministically renders realistic HTML/CSS pages via Playwright Chromium with seeded UI defects and independent ground-truth JSON specs.
2. **Strict Ground-Truth Isolation:** Sends **only** the captured screenshot and inspection question to Gemini Vision, verifying model output locally against expected polarity, target UI elements, numeric totals, and status evidence.
3. **Separated Real-World QA:** Provides an isolated workflow for uploading and inspecting real application screenshots (`PNG`, `JPG`, `WEBP`) without contaminating benchmark datasets or reports.

---

## Track 2 Relevance

Track 2 emphasizes reliable, verifiable multimodal AI systems and automated software engineering / QA agents. ScreenTruth AI contributes directly to trustworthy vision-based UI evaluation by:
- Separating **vision model capability metrics** (`CORRECT`, `INCORRECT`, `AMBIGUOUS`) from **operational infrastructure failures** (`API_ERROR`, `SYSTEM_ERROR`).
- Preventing ground-truth leakage through strict function boundaries (`build_evaluation_prompt(question: str)` has no access to expected answers).
- Quantifying visual blind spots by **defect category**, **website template**, and **difficulty tier** (`easy`, `medium`, `hard`) with reproducible seeds and saved evidence artifacts.

---

## Key Features & Use Cases

- **Module 1 — Testing Studio (`Screenshot Engine: Playwright`)**
  - Renders three realistic UI templates (`ecommerce_product`, `analytics_dashboard`, `hotel_booking`) across four defect classes (`missing_element`, `incorrect_information`, `overlapping_text`, `incorrect_status`).
  - Supports deterministic random seeds, three difficulty tiers (`easy`, `medium`, `hard`), single-case generation, and batch 60-case benchmark suite verification.
- **Module 2 — Benchmark Dashboard (`Vision Engine: Gemini Vision`)**
  - Runs filtered or full 60-case Gemini Vision evaluations with structured Pydantic JSON outputs (`VisionAnswerSchema`) and exponential backoff retries for transient `429`/`500`/`502`/`503`/timeout failures.
  - Displays **Completion Rate**, **Model Answer Accuracy** (among answered cases, counting `AMBIGUOUS` as not correct), and **API / System Error Rate** side by side.
  - Distinguishes `.env` configured model (`gemini-2.5-flash`) from the actual evaluated model recorded per result (`gemini-3.5-flash-lite` in the latest v2 report).
  - Surfaces blind-spot rankings, 0–100% Altair breakdown charts, template × defect accuracy matrices, side-by-side task inspection, and JSON/Markdown/CSV exports.
- **Module 3 — Real Screenshot QA (`Vision Engine: Gemini Vision`)**
  - Accepts user-uploaded `PNG`, `JPG`, `JPEG`, or `WEBP` screenshots and evaluates custom visual QA questions.
  - Supports exploratory ungraded audits (`UNGRADED`) as well as optional user-supplied ground-truth verification (`CORRECT`, `INCORRECT`, `AMBIGUOUS`).
  - Stores uploads (`data/real_screenshots/`) and reports (`reports/real_tests/`) completely outside synthetic benchmark artifacts.

> **Scope Note:** ScreenTruth AI evaluates controlled Playwright-rendered HTML templates (Module 1/2) and user-uploaded screenshots (Module 3). It does **not** perform automatic multi-page website crawling.

---

## Installation & Windows Setup

### Prerequisites
- Python 3.11+ (verified on Python 3.13.7 on Windows)
- A Google Gemini API key

### Setup Steps (Windows PowerShell)

```powershell
# 1. Clone or open the project directory
cd path\to\SCREENTRUTH-AI

# 2. Create and activate a virtual environment
python -m venv .venv
.\.venv\Scripts\Activate.ps1

# 3. Install pinned dependencies
pip install -r requirements.txt

# 4. Install Playwright headless Chromium browser binary
playwright install chromium

# 5. Configure environment variables
Copy-Item .env.example .env
# Edit .env and set GEMINI_API_KEY=<your actual Gemini API key>
```

---

## How to Run the Application

```powershell
# Launch the Streamlit dashboard
.\.venv\Scripts\streamlit.exe run app.py
```

Run the automated test suite (`28` tests, mocked offline without consuming API quota):

```powershell
.\.venv\Scripts\pytest.exe -v
```

---

## How to Use All Three Modules

1. **Testing Studio (Module 1):**
   - Choose a **Website Template**, **Controlled Defect Type**, **Difficulty Tier**, and **Random Seed**.
   - Click **Generate Screenshot** to render the PNG and inspect its isolated Ground-Truth & Reproducibility details.
   - Optionally expand **60-Case Benchmark Suite** to generate or verify all 60 deterministic cases (`data/benchmark_manifest.json`) without overwriting existing tasks.
2. **Benchmark Dashboard (Module 2):**
   - Inspect **Configured (.env)** vs **Evaluated Model (Actual)**, dataset filters, and saved reports in `reports/`.
   - Select the latest report (`benchmark_60_report_v2_20261206T094459Z.json`) or run a filtered live evaluation against Gemini Vision.
   - Review KPI cards, 0–100% defect/template/difficulty charts, Blind-Spot Analysis, failure screenshots, and the Per-Task Evaluation Inspector, or export JSON/Markdown/CSV.
3. **Real Screenshot QA (Module 3):**
   - Upload a `.png`, `.jpg`, `.jpeg`, or `.webp` screenshot and enter an optional **Page / App Label** and a **Visual Inspection Question**.
   - Leave **Optional Ground-Truth Verification** blank for an exploratory `UNGRADED` audit, or enter an expected answer / defect details to grade locally.
   - Click **Evaluate Uploaded Screenshot**, inspect Gemini's answer and observed evidence, export JSON/Markdown/CSV, or reload past runs from `reports/real_tests/`.

---

## Technology Stack

| Layer | Technology | Role |
| --- | --- | --- |
| Frontend UI | Streamlit (`1.68.0`), Altair (`6.3.0`), Pandas (`3.1.2`) | Interactive 3-tab SaaS dashboard, 0–100% charts, styled verdict tables |
| Screenshot Renderer | Playwright (`1.65.3`), Chromium, Pillow (`13.0.0`) | Deterministic synthetic HTML/CSS rendering and image validation |
| Vision Model SDK | `google-genai` (`3.7.0`), Pydantic (`2.14.4`) | Structured Gemini Vision requests (`VisionAnswerSchema`) & MIME handling |
| Configuration | `python-dotenv` (`1.2.4`) | Secure local loading of `GEMINI_API_KEY` and `GEMINI_MODEL` |
| Testing | `pytest` (`9.2.0`) | Unit, integration, retry, chart, and Streamlit `AppTest` UI verification |
