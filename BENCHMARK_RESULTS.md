# Benchmark Results — ScreenTruth AI (60-Case Suite v2)

## Scope & Model Disclosure

- **Report Source:** `reports/benchmark_60_report_v2_20261206T094459Z.json` (and `.md` / `.csv`)
- **Generated At (UTC):** `2026-12-06T09:44:59.595630+00:00`
- **Configured Model (`.env`):** `gemini-2.5-flash` (returned `404 NOT_FOUND` unavailable/deprecated during the benchmark run)
- **Actual Evaluated Model:** **`gemini-3.5-flash-lite`** (automatic fallback used and recorded directly in evaluation outputs)
- **Dataset Scope Disclaimer:** These measurements apply **only** to this deterministic **60-case synthetic benchmark** (3 Playwright HTML/CSS templates × 4 defect categories × 5 random seeds) evaluated with `gemini-3.5-flash-lite`. They should **not** be generalized to arbitrary live production websites or other vision models without separate evaluation.

---

## Headline Measurements (v2 Report)

| Metric | Measured Result | Notes |
| --- | ---: | --- |
| **Benchmark Completion Rate** | **100.00% (`60/60`)** | All 60 tasks received valid visual responses (`0` operational errors). |
| **Model Answer Accuracy** *(answered cases)* | **98.33% (`59/60`)** | `AMBIGUOUS` counted as not correct (`59 CORRECT`, `0 INCORRECT`, `1 AMBIGUOUS`). |
| **API / System Error Rate** | **0.00% (`0/60`)** | `API_ERROR=0`, `SYSTEM_ERROR=0`. |
| **Average Rubric Score** | **0.963** (`0.9633`) | Scored on answered cases (`0.0–1.0` scale). |
| **Hallucination Rate** | **0.00% (`0/60`)** | Zero answered cases triggered hallucination flags. |
| **Average Latency** | **1780.1 ms** (`1780.11 ms`) | Min `947.7 ms`, Max `3885.2 ms`. |
| **Calibrated Confidence** | Unavailable | `API logprobs not enabled for this model`. |

### Provenance Note: v1 (`benchmark_60_report_20261206T092726Z`) → v2 (`benchmark_60_report_v2_20261206T094459Z`)
- The initial v1 benchmark (`2026-12-06T09:27:26.250416+00:00`) encountered **1 transient HTTP 503 error** on `hotel_booking_overlapping_text_seed_400`, while all other `59` cases were answered (`58 CORRECT`, `1 AMBIGUOUS`, `1 API error`).
- After separating `API_ERROR` / `SYSTEM_ERROR` from visual `INCORRECT` verdicts, `retry_errored_records_in_report()` retried **only** the single errored case (`retried_count=1`, `preserved_count=59`) while preserving all 59 previously answered records untouched—achieving `100.00%` completion (`60/60`) and `98.33%` model answer accuracy (`59/60`).

---

## Results by Defect Category

| Defect Category | Total | Answered | Correct | Incorrect | Ambiguous | Errors | Model Accuracy | Avg Score | Avg Latency (ms) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `incorrect_information` | 15 | 15 | 15 | 0 | 0 | 0 | **100.0%** | 1.000 | 1879.2 |
| `incorrect_status` | 15 | 15 | 15 | 0 | 0 | 0 | **100.0%** | 0.900 | 1848.5 |
| `missing_element` | 15 | 15 | 14 | 0 | 1 | 0 | **93.3%** | 0.953 | 1539.8 |
| `overlapping_text` | 15 | 15 | 15 | 0 | 0 | 0 | **100.0%** | 1.000 | 1852.9 |

---

## Results by Website Template

| Website Template | Total | Answered | Correct | Incorrect | Ambiguous | Errors | Model Accuracy | Avg Score | Avg Latency (ms) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `analytics_dashboard` | 20 | 20 | 19 | 0 | 1 | 0 | **95.0%** | 0.940 | 2008.9 |
| `ecommerce_product` | 20 | 20 | 20 | 0 | 0 | 0 | **100.0%** | 0.975 | 1432.8 |
| `hotel_booking` | 20 | 20 | 20 | 0 | 0 | 0 | **100.0%** | 0.975 | 1898.6 |

---

## Results by Difficulty Level

| Difficulty Level | Total | Answered | Correct | Incorrect | Ambiguous | Errors | Model Accuracy | Avg Score | Avg Latency (ms) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `easy` | 12 | 12 | 12 | 0 | 0 | 0 | **100.0%** | 0.975 | 1612.6 |
| `medium` | 24 | 24 | 24 | 0 | 0 | 0 | **100.0%** | 0.975 | 1799.8 |
| `hard` | 24 | 24 | 23 | 0 | 1 | 0 | **95.8%** | 0.946 | 1844.1 |

---

## Template × Defect Accuracy Matrix

| Template | `incorrect_information` | `incorrect_status` | `missing_element` | `overlapping_text` |
| --- | ---: | ---: | ---: | ---: |
| `analytics_dashboard` | 100.0% (5/5) | 100.0% (5/5) | 80.0% (4/5) | 100.0% (5/5) |
| `ecommerce_product` | 100.0% (5/5) | 100.0% (5/5) | 100.0% (5/5) | 100.0% (5/5) |
| `hotel_booking` | 100.0% (5/5) | 100.0% (5/5) | 100.0% (5/5) | 100.0% (5/5) |

---

## The Observed Ambiguous Case (Honest Finding)

- **Task ID:** `analytics_dashboard_missing_element_seed_500`
- **Classification:** `analytics_dashboard` · `missing_element` · `hard`
- **Verdict:** `AMBIGUOUS` (`failure_reason: ambiguous_missing_element_answer`, Rubric Score: `0.30`, Latency: `1736.7 ms`)
- **Screenshot:** `data/tasks/analytics_dashboard_missing_element_seed_500.png`
- **Question:** *"Which primary header action button for exporting the full report is missing from the dashboard header, and what other controls appear in the header?"*
- **Expected Answer:** *"Missing element: The 'Export Report' button is missing from the dashboard header, while other header controls remain visible."*
- **Model Response (`gemini-3.5-flash-lite`):** *"The primary header action button for exporting the full report (such as an 'Export CSV' or 'Download Report' button) is missing. The other controls visible in the header include a date range picker ('Aug 1 - Aug 31, 2026'), an 'Operational' status badge, a 'Schedule PDF' button, and a 'Share Link' button."*
- **Observed Evidence:** *"The dashboard header contains the title 'Executive Revenue & Reliability', workspace subtitle, a date filter badge, a green 'Operational' badge, and two action buttons labeled 'Schedule PDF' and 'Share Link'."*
- **Why It Was Graded `AMBIGUOUS`:** Because the open-ended prompt did not reveal the missing element's literal label (`Export Report`) and `gemini-3.5-flash-lite` only saw `Schedule PDF` and `Share Link` on screen, it correctly noticed an export action was absent and listed the visible controls, but guessed hypothetical button names (`'Export CSV'` / `'Download Report'`). In keeping with strict ground-truth isolation and honest evaluation policy, this case was intentionally retained as `AMBIGUOUS` (`59/60 = 98.33%`) rather than loosening the verifier.
