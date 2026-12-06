# ScreenTruth AI — 3-Minute Hackathon Demo Script

**Project Tagline:** *See the Bug. Prove the Truth.*  
**Theme:** Graphite Black + Electric Orange Visual QA & Vision Model Benchmarking Suite

---

## 0:00 – 0:30 | Problem Statement & Key Innovation

- **Spoken Pitch:**
  > "Traditional UI tests assert against the DOM—meaning overlapping labels, missing primary buttons, broken status badges, and wrong on-screen subtotal math often slip into production looking broken to users. Meanwhile, if you ask an AI vision model to inspect a screenshot, how do you *prove* it isn't hallucinating—or confuse an API `503` timeout with a visual failure?
  >
  > That's why we built **ScreenTruth AI**: *See the Bug. Prove the Truth.* It pairs deterministic Playwright defect generation with blind Gemini Vision evaluation and isolated ground-truth verification."
- **On Screen:** Show the **ScreenTruth AI** top command shell, sidebar live telemetry (`Configured (.env): gemini-2.5-flash` vs `Evaluated Report: gemini-3.5-flash-lite`), and the 4-step workflow bar (`Screenshot Input → Gemini Vision Analysis → Independent Ground-Truth Verification → Accuracy & Blind-Spot Report`).

---

## 0:30 – 1:15 | Module 1: Testing Studio (`Screenshot Engine: Playwright`)

- **Action:** Click the **Testing Studio** tab.
  1. Select **Website Template:** `Analytics Dashboard` (or `E-commerce Product Page`).
  2. Select **Controlled Defect Type:** `Incorrect Status` or `Overlapping Text`.
  3. Pick **Difficulty Tier:** `Hard` and **Random Seed:** `500`, then click **Generate Screenshot**.
- **Talking Points:**
  > "Testing Studio uses headless Playwright Chromium to render realistic pages with controlled, reproducible defects. Notice the full Task ID bar, aligned metadata cards, and prominent preview stage. Under **Ground-Truth & Reproducibility Details**, the expected answer and displayed vs. correct values are stored locally—and **never** sent to Gemini."

---

## 1:15 – 2:00 | Module 2: Benchmark Dashboard (`Vision Engine: Gemini Vision`)

- **Action:** Click the **Benchmark Dashboard** tab with `benchmark_60_report_v2_20261206T094459Z.json` loaded.
  1. Highlight the explicit model separation: `.env` configured default `gemini-2.5-flash` (404 fallback) vs **Actual Evaluated Model `gemini-3.5-flash-lite`**.
  2. Scroll to **Evaluation Summary** KPI cards:
     - **Completion Rate:** `100.0%` (`60/60`)
     - **Model Answer Accuracy:** `98.3%` (`59/60`, counting `AMBIGUOUS` as not correct)
     - **API / System Error Rate:** `0.0%` (`0/60`)
     - **Avg Latency:** `1780 ms`
  3. Show the 0–100% defect/template/difficulty charts (`93.3%` on `missing_element`, `95.0%` on `analytics_dashboard`, `95.8%` on `hard`), then open the **Visual Failure Example** (`analytics_dashboard_missing_element_seed_500`).
- **Talking Points:**
  > "Our second key innovation is evaluation honesty: v1 hit one transient `503` error, which our engine isolates as `API_ERROR` rather than blaming the model's eyes, then retries *only* that errored case in v2. Notice the single remaining `AMBIGUOUS` case (`seed_500`): because we never leak ground truth, the model saw `'Schedule PDF'` and `'Share Link'` and rightly knew an export CTA was missing, but couldn't guess the hidden literal label `'Export Report'`."

---

## 2:00 – 2:45 | Module 3: Real Screenshot QA (`Vision Engine: Gemini Vision`)

- **Action:** Click the **Real Screenshot QA** tab.
  1. Upload a real app screenshot (`PNG`/`JPG`/`WEBP`) via the drag-and-drop dropzone.
  2. Enter a **Page / App Label** (e.g., `Checkout Staging`) and a **Visual Inspection Question** (e.g., *"Is the primary Submit button visible and consistent with the page status?"*).
  3. Optionally expand **Optional Ground-Truth Verification** to demonstrate scoring against a user-supplied expected answer, or leave it blank for an `UNGRADED` exploratory inspection.
  4. Click **Evaluate Uploaded Screenshot** and point out the **Actual Model Used**, observed visual evidence card, JSON/Markdown/CSV export buttons, and isolated `reports/real_tests/` archive.

---

## 2:45 – 3:00 | Closing Summary

- **Spoken Close:**
  > "ScreenTruth AI delivers reproducible visual defect generation, leak-proof Gemini Vision evaluation, error-isolated benchmarking with `98.33%` measured accuracy across 60 controlled cases on `gemini-3.5-flash-lite`, and immediate real-screenshot QA in one cohesive platform. Thank you!"
