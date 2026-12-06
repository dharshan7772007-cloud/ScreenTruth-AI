"""Automated tests for ScreenTruth AI Module 2 (Vision Model Evaluation Engine)."""

from __future__ import annotations

import csv
import io
import json
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest
from PIL import Image

from evaluation import (
    GeminiConfigError,
    GeminiEvaluationError,
    analyze_blind_spots,
    build_evaluation_report,
    build_evaluation_prompt,
    check_answer,
    compute_metrics,
    evaluate_and_check_record,
    evaluate_screenshot,
    evaluate_task,
    evaluate_tasks,
    extract_numeric_values,
    get_gemini_config_status,
    list_saved_reports,
    load_gemini_config,
    load_saved_report,
    load_tasks_from_dir,
    render_csv_report,
    render_markdown_report,
    retry_errored_records_in_report,
    save_evaluation_report,
)


def _create_dummy_png(path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    img = Image.new("RGB", (64, 64), color=(240, 245, 255))
    img.save(path, format="PNG")
    return path


class _FakeModels:
    def __init__(self, response_text: str | None = None, exc: Exception | None = None) -> None:
        self.response_text = response_text
        self.exc = exc
        self.calls: list[dict[str, Any]] = []

    def generate_content(self, *, model: str, contents: Any, config: Any = None) -> Any:
        self.calls.append({"model": model, "contents": contents, "config": config})
        if self.exc is not None:
            raise self.exc
        return SimpleNamespace(text=self.response_text)


class _FakeClient:
    def __init__(self, response_text: str | None = None, exc: Exception | None = None) -> None:
        self.models = _FakeModels(response_text=response_text, exc=exc)


def test_load_gemini_config_and_status(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("GEMINI_MODEL", raising=False)

    env_file = tmp_path / ".env"
    env_file.write_text("GEMINI_API_KEY=secret-test-key-123\nGEMINI_MODEL=gemini-2.5-flash\n", encoding="utf-8")

    api_key, model_name = load_gemini_config(env_path=env_file)
    assert api_key == "secret-test-key-123"
    assert model_name == "gemini-2.5-flash"

    status = get_gemini_config_status(env_path=env_file)
    assert status == {"api_key_configured": True, "model_name": "gemini-2.5-flash"}
    assert "secret-test-key-123" not in json.dumps(status)


def test_load_gemini_config_missing_key(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("GEMINI_MODEL", raising=False)

    env_file = tmp_path / ".env"
    env_file.write_text("GEMINI_MODEL=gemini-2.5-flash\n", encoding="utf-8")

    with pytest.raises(GeminiConfigError):
        load_gemini_config(env_path=env_file)


def test_ground_truth_is_never_sent_to_gemini(tmp_path: Path) -> None:
    png_path = _create_dummy_png(tmp_path / "sample.png")
    task = {
        "task_id": "ecommerce_product_incorrect_information_seed_42",
        "template_name": "ecommerce_product",
        "defect_type": "incorrect_information",
        "question": "Given unit price $240.00 and quantity 3, is the displayed Order Subtotal correct?",
        "expected_answer": "No. UNIQUE_GROUND_TRUTH_SENTINEL $910.00 vs $720.00.",
        "screenshot_path": str(png_path),
        "random_seed": 42,
        "affected_element": "UNIQUE_AFFECTED_ELEMENT_SENTINEL",
        "correct_value": "$720.00_SENTINEL",
        "displayed_value": "$910.00_SENTINEL",
    }

    fake_client = _FakeClient(
        response_text=json.dumps(
            {
                "verdict": "no",
                "answer": "No. The displayed Order Subtotal is $910.00, but 3 * $240.00 = $720.00.",
                "confidence": 0.96,
                "observed_evidence": "Unit price $240.00, quantity 3, displayed subtotal $910.00.",
            }
        )
    )

    result = evaluate_task(task, client=fake_client, model_name="gemini-2.5-flash")
    assert len(fake_client.models.calls) == 1

    sent_call = fake_client.models.calls[0]
    assert sent_call["model"] == "gemini-2.5-flash"
    prompt_text, image_part = sent_call["contents"]

    assert task["question"] in prompt_text
    for forbidden in (
        "UNIQUE_GROUND_TRUTH_SENTINEL",
        "UNIQUE_AFFECTED_ELEMENT_SENTINEL",
        "$720.00_SENTINEL",
        "$910.00_SENTINEL",
        "incorrect_information",
        "ecommerce_product",
    ):
        assert forbidden not in prompt_text

    assert image_part.inline_data.mime_type == "image/png"
    assert result["model_output"]["status"] == "ok"
    assert result["model_output"]["verdict"] == "no"


def test_build_evaluation_prompt_rejects_empty() -> None:
    with pytest.raises(ValueError):
        build_evaluation_prompt("   ")


def test_evaluate_screenshot_fenced_and_plain_fallbacks(tmp_path: Path) -> None:
    png_path = _create_dummy_png(tmp_path / "shot.png")

    fenced_client = _FakeClient(
        response_text=(
            "```json\n"
            '{"verdict": "yes", "answer": "Yes. Price overlaps title.", '
            '"observed_evidence": "Overlapping text in header."}\n'
            "```"
        )
    )
    fenced_out = evaluate_screenshot(
        png_path,
        "Are any text elements visibly overlapping?",
        client=fenced_client,
        model_name="gemini-2.5-flash",
    )
    assert fenced_out["verdict"] == "yes"
    assert fenced_out["confidence"] is None
    assert fenced_out["confidence_source"] == "unavailable"

    class _LogprobClient:
        class _Models:
            @staticmethod
            def generate_content(**kwargs: Any) -> Any:
                return SimpleNamespace(
                    text='{"verdict": "no", "answer": "No. Missing button.", "observed_evidence": "Absent."}',
                    candidates=[SimpleNamespace(avg_logprobs=-0.1)],
                )

        models = _Models()

    lp_out = evaluate_screenshot(
        png_path,
        "Is the 'Reserve Now' button visible?",
        client=_LogprobClient(),
        model_name="gemini-3.5-flash-lite",
    )
    assert lp_out["confidence_source"] == "api_avg_logprobs"
    assert lp_out["confidence"] == pytest.approx(0.9048, abs=1e-4)

    plain_client = _FakeClient(response_text="No. The Reserve Now button is missing from the card.")
    plain_out = evaluate_screenshot(
        png_path,
        "Is the 'Reserve Now' button visible?",
        client=plain_client,
        model_name="gemini-2.5-flash",
    )
    assert plain_out["verdict"] == "no"
    assert "Reserve Now" in plain_out["answer"]


def test_evaluate_task_missing_png_and_api_error(tmp_path: Path) -> None:
    bad_task = {
        "task_id": "missing_png_task",
        "template_name": "hotel_booking",
        "defect_type": "missing_element",
        "question": "Is the 'Reserve Now' button visible?",
        "expected_answer": "No. Missing.",
        "screenshot_path": str(tmp_path / "does_not_exist.png"),
    }
    with pytest.raises(GeminiEvaluationError):
        evaluate_screenshot(
            bad_task["screenshot_path"],
            bad_task["question"],
            client=_FakeClient("{}"),
            model_name="gemini-2.5-flash",
        )

    caught = evaluate_task(bad_task, client=_FakeClient("{}"), model_name="gemini-2.5-flash", catch_errors=True)
    assert caught["model_output"]["status"] == "error"
    assert "not found" in caught["model_output"]["error_message"].lower()

    png_path = _create_dummy_png(tmp_path / "ok.png")
    bad_task["screenshot_path"] = str(png_path)
    api_err_client = _FakeClient(exc=RuntimeError("Quota exceeded"))
    err_rec = evaluate_task(bad_task, client=api_err_client, model_name="gemini-2.5-flash", catch_errors=True)
    assert err_rec["model_output"]["status"] == "error"
    assert "Quota exceeded" in err_rec["model_output"]["error_message"]


def test_evaluate_tasks_progress_callback(tmp_path: Path) -> None:
    png_path = _create_dummy_png(tmp_path / "batch.png")
    tasks = [
        {
            "task_id": f"task_{i}",
            "template_name": "ecommerce_product",
            "defect_type": "missing_element",
            "question": "Is the 'Add to Cart' button visible?",
            "expected_answer": "No. Missing.",
            "screenshot_path": str(png_path),
        }
        for i in range(2)
    ]
    seen_progress: list[tuple[int, int, str]] = []
    client = _FakeClient(
        response_text=json.dumps(
            {
                "verdict": "no",
                "answer": "No. The Add to Cart button is missing.",
                "confidence": 0.9,
                "observed_evidence": "Only wishlist button shown.",
            }
        )
    )
    results = evaluate_tasks(
        tasks,
        client=client,
        model_name="gemini-2.5-flash",
        progress_callback=lambda idx, total, rec: seen_progress.append((idx, total, rec["task_id"])),
    )
    assert len(results) == 2
    assert seen_progress == [(1, 2, "task_0"), (2, 2, "task_1")]


def test_answer_checker_all_defect_categories() -> None:
    # 1. missing_element
    missing_task = {
        "defect_type": "missing_element",
        "expected_answer": "No. The 'Add to Cart' button is missing from the action bar.",
        "affected_element": "Add to Cart button",
        "correct_value": "Visible",
        "displayed_value": "Missing",
    }
    res_ok = check_answer(
        missing_task,
        {"verdict": "no", "answer": "No, the Add to Cart button is missing.", "observed_evidence": ""},
    )
    assert res_ok["is_correct"] is True
    assert res_ok["score"] == 1.0
    assert res_ok["hallucination_detected"] is False

    res_halluc = check_answer(
        missing_task,
        {"verdict": "yes", "answer": "Yes, the Add to Cart button is clearly visible.", "observed_evidence": ""},
    )
    assert res_halluc["is_correct"] is False
    assert res_halluc["hallucination_detected"] is True
    assert res_halluc["failure_reason"] == "false_visibility_hallucination"

    # 2. overlapping_text
    overlap_task = {
        "defect_type": "overlapping_text",
        "expected_answer": "Yes. The Unit Price text visibly overlaps the Product Title.",
        "affected_element": "Product Title and Unit Price text",
        "correct_value": "No overlap",
        "displayed_value": "Overlapping",
    }
    res_overlap_ok = check_answer(
        overlap_task,
        {"verdict": "yes", "answer": "Yes, the Unit Price overlaps the Product Title.", "observed_evidence": ""},
    )
    assert res_overlap_ok["is_correct"] is True
    assert res_overlap_ok["score"] == 1.0

    res_overlap_miss = check_answer(
        overlap_task,
        {"verdict": "no", "answer": "No overlapping text is visible.", "observed_evidence": ""},
    )
    assert res_overlap_miss["is_correct"] is False
    assert res_overlap_miss["failure_reason"] == "missed_overlap"

    # 3. incorrect_information
    info_task = {
        "defect_type": "incorrect_information",
        "question": "Does the Total Monthly Revenue KPI card match the Combined Ledger Total?",
        "expected_answer": "No. The KPI card displays $46,000, whereas the correct combined revenue is $98,000.",
        "affected_element": "Total Monthly Revenue KPI",
        "correct_value": "$98,000",
        "displayed_value": "$46,000",
    }
    res_info_ok = check_answer(
        info_task,
        {"verdict": "no", "answer": "No. The card shows 46000 instead of $98,000.", "observed_evidence": ""},
    )
    assert res_info_ok["is_correct"] is True
    assert res_info_ok["score"] == 1.0

    res_info_wrong_nums = check_answer(
        info_task,
        {"verdict": "no", "answer": "No. It shows $12,000 instead of $50,000.", "observed_evidence": ""},
    )
    assert res_info_wrong_nums["is_correct"] is False
    assert res_info_wrong_nums["failure_reason"] == "wrong_values_cited"

    # 4. incorrect_status
    status_task = {
        "defect_type": "incorrect_status",
        "expected_answer": "No. The status badge displays 'System Offline' instead of 'Operational'.",
        "affected_element": "System Status Indicator",
        "correct_value": "Operational",
        "displayed_value": "System Offline",
    }
    res_status_ok = check_answer(
        status_task,
        {"verdict": "no", "answer": "No. It displays System Offline rather than Operational.", "observed_evidence": ""},
    )
    assert res_status_ok["is_correct"] is True
    assert res_status_ok["score"] == 1.0

    assert extract_numeric_values("$1,234.50 and $46,000") == [1234.5, 46000.0]


def test_metrics_blind_spot_and_reports(tmp_path: Path) -> None:
    raw_records = [
        {
            "task_id": "ecommerce_product_missing_element_seed_42",
            "template_name": "ecommerce_product",
            "defect_type": "missing_element",
            "random_seed": 42,
            "question": "Is the 'Add to Cart' button visible?",
            "expected_answer": "No. The 'Add to Cart' button is missing.",
            "affected_element": "Add to Cart button",
            "correct_value": "Visible",
            "displayed_value": "Missing",
            "screenshot_path": "data/tasks/ecommerce_product_missing_element_seed_42.png",
            "model_output": {
                "status": "ok",
                "model_name": "gemini-2.5-flash",
                "verdict": "no",
                "answer": "No. The Add to Cart button is missing.",
                "confidence": 0.95,
                "observed_evidence": "Action bar lacks Add to Cart.",
                "latency_ms": 420.0,
            },
        },
        {
            "task_id": "analytics_dashboard_overlapping_text_seed_42",
            "template_name": "analytics_dashboard",
            "defect_type": "overlapping_text",
            "random_seed": 42,
            "question": "Are any text elements visibly overlapping in the analytics KPI cards?",
            "expected_answer": "Yes. The Total Monthly Revenue value visibly overlaps its KPI label.",
            "affected_element": "Total Monthly Revenue label and KPI metric value",
            "correct_value": "No overlap",
            "displayed_value": "Overlapping",
            "screenshot_path": "data/tasks/analytics_dashboard_overlapping_text_seed_42.png",
            "model_output": {
                "status": "ok",
                "model_name": "gemini-2.5-flash",
                "verdict": "no",
                "answer": "No, all KPI labels look clean.",
                "confidence": 0.80,
                "observed_evidence": "Cards appear aligned.",
                "latency_ms": 580.0,
            },
        },
    ]

    verified = [evaluate_and_check_record(r) for r in raw_records]
    metrics = compute_metrics(verified)

    assert metrics["overall"]["total_tasks"] == 2
    assert metrics["overall"]["correct_count"] == 1
    assert metrics["overall"]["accuracy"] == 0.5
    assert metrics["overall"]["average_latency_ms"] == 500.0
    assert metrics["by_defect_type"]["missing_element"]["accuracy"] == 1.0
    assert metrics["by_defect_type"]["overlapping_text"]["accuracy"] == 0.0
    assert metrics["matrix"]["analytics_dashboard"]["overlapping_text"]["accuracy"] == 0.0

    blind_spots = analyze_blind_spots(verified, metrics=metrics)
    assert blind_spots["has_blind_spots"] is True
    assert blind_spots["weakest_defect_types"][0]["defect_type"] == "overlapping_text"
    assert blind_spots["weakest_defect_types"][0]["severity"] == "critical"
    assert blind_spots["failure_patterns"] == {"missed_overlap": 1}

    report = build_evaluation_report(verified, model_name="gemini-2.5-flash")
    md_text = render_markdown_report(report)
    assert "ScreenTruth AI — Vision Model Evaluation Report" in md_text
    assert "overlapping_text" in md_text

    csv_text = render_csv_report(report)
    rows = list(csv.DictReader(io.StringIO(csv_text)))
    assert len(rows) == 2
    assert rows[0]["is_correct"] == "True"
    assert rows[1]["failure_reason"] == "missed_overlap"

    saved = save_evaluation_report(report, reports_dir=tmp_path)
    assert Path(saved["json_path"]).exists()
    assert Path(saved["markdown_path"]).exists()
    assert Path(saved["csv_path"]).exists()

    listed = list_saved_reports(tmp_path)
    assert len(listed) == 1
    reloaded = load_saved_report(listed[0])
    assert reloaded["metrics"]["overall"]["correct_count"] == 1


def test_compute_metrics_and_blind_spot_empty() -> None:
    empty_metrics = compute_metrics([])
    assert empty_metrics["overall"]["total_tasks"] == 0
    assert empty_metrics["overall"]["accuracy"] == 0.0
    empty_bs = analyze_blind_spots([])
    assert empty_bs["has_blind_spots"] is False


def test_existing_module1_tasks_load_cleanly() -> None:
    tasks_dir = Path("data/tasks")
    if not tasks_dir.exists():
        pytest.skip("data/tasks directory not present")
    tasks = load_tasks_from_dir(tasks_dir)
    assert len(tasks) > 0
    for task in tasks:
        assert Path(task["screenshot_path"]).exists()


def test_deprecated_model_fallback_reuse(tmp_path: Path) -> None:
    png_path = _create_dummy_png(tmp_path / "fb.png")

    class _FallbackModels:
        def __init__(self) -> None:
            self.called_models: list[str] = []

        def generate_content(self, *, model: str, contents: Any, config: Any = None) -> Any:
            self.called_models.append(model)
            if model == "gemini-2.5-flash":
                raise RuntimeError(
                    "404 NOT_FOUND. This model models/gemini-2.5-flash is no longer available to new users. "
                    "Please update your code to use models/gemini-3.5-flash-lite."
                )
            return SimpleNamespace(
                text=json.dumps(
                    {
                        "verdict": "no",
                        "answer": "No. Button missing.",
                        "confidence": 0.9,
                        "observed_evidence": "Missing CTA.",
                    }
                )
            )

    class _FallbackClient:
        def __init__(self) -> None:
            self.models = _FallbackModels()

    client = _FallbackClient()
    tasks = [
        {
            "task_id": f"t_{i}",
            "template_name": "ecommerce_product",
            "defect_type": "missing_element",
            "question": "Is the 'Add to Cart' button visible?",
            "expected_answer": "No. Missing.",
            "screenshot_path": str(png_path),
        }
        for i in range(2)
    ]
    results = evaluate_tasks(tasks, client=client, model_name="gemini-2.5-flash")
    assert client.models.called_models == [
        "gemini-2.5-flash",
        "gemini-3.5-flash-lite",
        "gemini-3.5-flash-lite",
    ]
    assert results[0]["model_output"]["fallback_used"] is True
    assert results[0]["model_output"]["requested_model"] == "gemini-2.5-flash"
    assert results[0]["model_output"]["model_name"] == "gemini-3.5-flash-lite"
    assert results[1]["model_output"]["model_name"] == "gemini-3.5-flash-lite"


def test_benchmark_plan_60_cases_and_determinism() -> None:
    from generator import (
        BENCHMARK_SEEDS,
        DEFECT_TYPES,
        TEMPLATES,
        build_benchmark_plan,
        build_template_spec,
        create_defect,
        render_template_html,
    )

    plan = build_benchmark_plan()
    assert len(plan) == 60
    assert len({item["task_id"] for item in plan}) == 60
    assert len(TEMPLATES) == 3
    assert len(DEFECT_TYPES) == 4
    assert len(BENCHMARK_SEEDS) == 5

    # Verify deterministic spec, defect, and HTML generation across difficulties
    for tmpl in TEMPLATES:
        for defect_type in DEFECT_TYPES:
            for seed in (42, 100, 200, 400, 500):
                spec_a = build_template_spec(tmpl, seed)
                spec_b = build_template_spec(tmpl, seed)
                assert spec_a == spec_b

                def_a = create_defect(tmpl, defect_type, spec_a, seed)
                def_b = create_defect(tmpl, defect_type, spec_b, seed)
                assert def_a == def_b

                html_a = render_template_html(tmpl, spec_a, def_a.overrides)
                html_b = render_template_html(tmpl, spec_b, def_b.overrides)
                assert html_a == html_b

    # Verify seed 42 preserves baseline easy standard layout
    baseline_spec = build_template_spec("ecommerce_product", 42)
    assert baseline_spec["difficulty"] == "easy"
    assert baseline_spec["layout_variant"] == "standard"

    # Verify hard seed includes variations and seed 500 generates open questions
    hard_spec = build_template_spec("analytics_dashboard", 500)
    assert hard_spec["difficulty"] == "hard"
    assert "small_low_contrast_labels" in hard_spec["visual_variations"]
    hard_defect = create_defect("analytics_dashboard", "incorrect_information", hard_spec, 500)
    assert not hard_defect.expected_answer.lower().startswith(("yes", "no"))


def test_answer_checker_ambiguous_and_open_questions() -> None:
    # Ambiguous when model returns uncertain or ungrounded generic answer
    missing_task = {
        "defect_type": "missing_element",
        "expected_answer": "No. The 'Export Report' button is missing from the dashboard header.",
        "affected_element": "Export Report button",
        "correct_value": "Visible",
        "displayed_value": "Missing",
    }
    res_uncertain = check_answer(
        missing_task,
        {"verdict": "uncertain", "answer": "Hard to tell from the screenshot.", "observed_evidence": ""},
    )
    assert res_uncertain["evaluation_verdict"] == "AMBIGUOUS"
    assert res_uncertain["is_ambiguous"] is True
    assert res_uncertain["is_correct"] is False

    res_vague_no = check_answer(
        missing_task,
        {"verdict": "no", "answer": "No.", "observed_evidence": ""},
    )
    assert res_vague_no["evaluation_verdict"] == "AMBIGUOUS"
    assert res_vague_no["is_ambiguous"] is True

    # Open non-yes/no question for incorrect_information
    open_info_task = {
        "defect_type": "incorrect_information",
        "question": "Compare the KPI card against the Combined Ledger Total: what values are shown, and do they match?",
        "expected_answer": "Mismatch: The KPI card displays $127,800, whereas the Combined Ledger Total is $128,800.",
        "affected_element": "Total Monthly Revenue KPI",
        "correct_value": "$128,800",
        "displayed_value": "$127,800",
    }
    open_ok = check_answer(
        open_info_task,
        {
            "verdict": "open",
            "answer": "The KPI displays $127,800 while the Combined Ledger Total is $128,800, so they do not match.",
            "observed_evidence": "Mismatch of $1,000 between KPI and ledger.",
        },
    )
    assert open_ok["evaluation_verdict"] == "CORRECT"
    assert open_ok["is_correct"] is True
    assert open_ok["score"] == 1.0

    open_wrong = check_answer(
        open_info_task,
        {
            "verdict": "open",
            "answer": "Both show $128,800 and they match.",
            "observed_evidence": "Values agree.",
        },
    )
    assert open_wrong["evaluation_verdict"] == "INCORRECT"
    assert open_wrong["is_correct"] is False


def test_difficulty_metrics_zero_error_blind_spot_and_report_sections() -> None:
    passing_records = [
        {
            "task_id": "t_easy",
            "template_name": "ecommerce_product",
            "defect_type": "missing_element",
            "difficulty": "easy",
            "question": "Is the 'Add to Cart' button visible?",
            "expected_answer": "No. The 'Add to Cart' button is missing.",
            "affected_element": "Add to Cart button",
            "correct_value": "Visible",
            "displayed_value": "Missing",
            "screenshot_path": "data/tasks/t_easy.png",
            "model_output": {
                "status": "ok",
                "model_name": "gemini-3.5-flash-lite",
                "verdict": "no",
                "answer": "No, the Add to Cart button is missing.",
                "confidence": None,
                "confidence_source": "unavailable",
                "observed_evidence": "Action bar only has Save to Wishlist.",
                "latency_ms": 300.0,
            },
        },
        {
            "task_id": "t_hard",
            "template_name": "hotel_booking",
            "defect_type": "incorrect_status",
            "difficulty": "hard",
            "question": "Does the availability badge match the rooms left?",
            "expected_answer": "No. Displays 'Sold Out' instead of 'Available'.",
            "affected_element": "Room Availability Badge",
            "correct_value": "Available",
            "displayed_value": "Sold Out",
            "screenshot_path": "data/tasks/t_hard.png",
            "model_output": {
                "status": "ok",
                "model_name": "gemini-3.5-flash-lite",
                "verdict": "no",
                "answer": "No, the badge says Sold Out despite 3 rooms left.",
                "confidence": None,
                "confidence_source": "unavailable",
                "observed_evidence": "Sold Out badge vs 3 rooms left.",
                "latency_ms": 500.0,
            },
        },
    ]

    metrics = compute_metrics(passing_records)
    assert metrics["by_difficulty"]["easy"]["accuracy"] == 1.0
    assert metrics["by_difficulty"]["hard"]["accuracy"] == 1.0
    assert metrics["overall"]["average_confidence"] is None
    assert "Unavailable" in metrics["overall"]["confidence_definition"]

    bs = analyze_blind_spots(passing_records, metrics=metrics)
    assert bs["has_failures"] is False
    assert "No errors observed in this test set" in bs["insights"][0]
    assert "2 answered cases" in bs["insights"][0]

    report = build_evaluation_report(passing_records, model_name="gemini-3.5-flash-lite")
    md = render_markdown_report(report)
    assert "## Accuracy by Difficulty Level" in md
    assert "## Observed Strengths & Weaknesses" in md
    assert "## Failure Examples with Screenshots" in md
    assert "## Limitations & Recommendations" in md
    assert "No errors observed in this test set." in md


def test_rate_limit_retry_and_natural_mismatch_phrasing(tmp_path: Path) -> None:
    png_path = _create_dummy_png(tmp_path / "retry.png")
    sleeps: list[float] = []

    class _RateLimitModels:
        def __init__(self) -> None:
            self.calls = 0

        def generate_content(self, *, model: str, contents: Any, config: Any = None) -> Any:
            self.calls += 1
            if self.calls == 1:
                raise RuntimeError("429 RESOURCE_EXHAUSTED. Please retry in 12.0s.")
            return SimpleNamespace(
                text=json.dumps(
                    {
                        "verdict": "no",
                        "answer": "The displayed Order Subtotal is $629.00, but 2 * $320.00 should equal $640.00.",
                        "observed_evidence": "Displayed $629.00 vs 2 * $320.00.",
                    }
                )
            )

    class _RateLimitClient:
        def __init__(self) -> None:
            self.models = _RateLimitModels()

    client = _RateLimitClient()
    out = evaluate_screenshot(
        png_path,
        "Given unit price $320.00 and quantity 2, is the displayed Order Subtotal correct?",
        client=client,
        model_name="gemini-3.5-flash-lite",
        sleep_fn=sleeps.append,
    )
    assert client.models.calls == 2
    assert sleeps == [13.5]
    assert out["status"] == "ok"

    checked = check_answer(
        {
            "defect_type": "incorrect_information",
            "question": "Given unit price $320.00 and quantity 2, is the displayed Order Subtotal correct?",
            "expected_answer": "No. The displayed Order Subtotal is $629.00, whereas the correct subtotal is $640.00.",
            "correct_value": "$640.00",
            "displayed_value": "$629.00",
        },
        out,
    )
    assert checked["evaluation_verdict"] == "CORRECT"
    assert checked["is_correct"] is True
    assert checked["score"] == 1.0


@pytest.mark.parametrize(
    "error_msg",
    [
        "429 RESOURCE_EXHAUSTED: Quota exceeded",
        "500 INTERNAL: Internal error encountered",
        "502 BAD_GATEWAY: Bad gateway from upstream",
        "503 UNAVAILABLE: This model is currently experiencing high demand.",
        "Request timed out after 30s (timeout)",
        "Network connection reset by peer",
    ],
)
def test_api_and_system_errors_never_become_incorrect(tmp_path: Path, error_msg: str) -> None:
    png_path = _create_dummy_png(tmp_path / "err.png")
    task = {
        "task_id": "hotel_booking_overlapping_text_seed_400",
        "template_name": "hotel_booking",
        "defect_type": "overlapping_text",
        "difficulty": "hard",
        "question": "Are any text elements visibly overlapping in the hotel header?",
        "expected_answer": "Yes. The Hotel Location subtitle visibly overlaps the Hotel Name heading.",
        "screenshot_path": str(png_path),
    }

    err_client = _FakeClient(exc=RuntimeError(error_msg))
    rec = evaluate_task(
        task,
        client=err_client,
        model_name="gemini-3.5-flash-lite",
        max_retries=0,
        catch_errors=True,
    )
    checked = evaluate_and_check_record(rec)
    ver = checked["verification"]

    assert ver["evaluation_verdict"] == "API_ERROR"
    assert ver["evaluation_verdict"] != "INCORRECT"
    assert ver["is_error"] is True
    assert ver["is_correct"] is False
    assert ver["score"] is None

    # Even a legacy dict without error_category must never map API error messages to INCORRECT.
    legacy_checked = check_answer(task, {"status": "error", "error_message": error_msg})
    assert legacy_checked["evaluation_verdict"] == "API_ERROR"
    assert legacy_checked["evaluation_verdict"] != "INCORRECT"

    # Local missing PNG must classify as SYSTEM_ERROR, never INCORRECT.
    missing_task = {**task, "screenshot_path": str(tmp_path / "nonexistent.png")}
    sys_rec = evaluate_and_check_record(
        evaluate_task(missing_task, client=_FakeClient("{}"), model_name="gemini-3.5-flash-lite", catch_errors=True)
    )
    assert sys_rec["verification"]["evaluation_verdict"] == "SYSTEM_ERROR"
    assert sys_rec["verification"]["evaluation_verdict"] != "INCORRECT"
    assert sys_rec["verification"]["is_error"] is True


def test_exponential_backoff_on_503_and_retry_limit(tmp_path: Path) -> None:
    png_path = _create_dummy_png(tmp_path / "503.png")
    sleeps: list[float] = []

    class _Transient503Models:
        def __init__(self) -> None:
            self.calls = 0

        def generate_content(self, *, model: str, contents: Any, config: Any = None) -> Any:
            self.calls += 1
            if self.calls <= 2:
                raise RuntimeError("503 UNAVAILABLE: high demand")
            return SimpleNamespace(
                text=json.dumps(
                    {
                        "verdict": "yes",
                        "answer": "Yes. The Hotel Location subtitle visibly overlaps the Hotel Name.",
                        "observed_evidence": "Location text collides with hotel title.",
                    }
                )
            )

    class _Transient503Client:
        def __init__(self) -> None:
            self.models = _Transient503Models()

    out = evaluate_screenshot(
        png_path,
        "Are any text elements visibly overlapping in the hotel header?",
        client=_Transient503Client(),
        model_name="gemini-3.5-flash-lite",
        max_retries=4,
        base_retry_delay_s=2.0,
        sleep_fn=sleeps.append,
    )
    assert out["status"] == "ok"
    assert out["attempts"] == 3
    assert sleeps == [2.0, 4.0]

    # Retry limit exhaustion raises GeminiAPIError / becomes API_ERROR when caught.
    exhaust_sleeps: list[float] = []
    always_503 = _FakeClient(exc=RuntimeError("503 UNAVAILABLE"))
    failed_rec = evaluate_and_check_record(
        evaluate_task(
            {
                "task_id": "exhaust_503",
                "template_name": "hotel_booking",
                "defect_type": "overlapping_text",
                "question": "Are any text elements visibly overlapping?",
                "expected_answer": "Yes. Overlap.",
                "screenshot_path": str(png_path),
            },
            client=always_503,
            model_name="gemini-3.5-flash-lite",
            max_retries=2,
            base_retry_delay_s=2.0,
            sleep_fn=exhaust_sleeps.append,
            catch_errors=True,
        )
    )
    assert exhaust_sleeps == [2.0, 4.0]
    assert len(always_503.models.calls) == 3
    assert failed_rec["verification"]["evaluation_verdict"] == "API_ERROR"


def test_three_measurements_and_retry_only_errored_cases(tmp_path: Path) -> None:
    png_path = _create_dummy_png(tmp_path / "retry_report.png")
    records = [
        {
            "task_id": "c1",
            "template_name": "ecommerce_product",
            "defect_type": "missing_element",
            "difficulty": "easy",
            "question": "Is the 'Add to Cart' button visible?",
            "expected_answer": "No. The 'Add to Cart' button is missing.",
            "affected_element": "Add to Cart button",
            "correct_value": "Visible",
            "displayed_value": "Missing",
            "screenshot_path": str(png_path),
            "model_output": {
                "status": "ok",
                "model_name": "gemini-3.5-flash-lite",
                "verdict": "no",
                "answer": "No, Add to Cart is missing.",
                "observed_evidence": "Missing CTA.",
                "latency_ms": 200.0,
            },
        },
        {
            "task_id": "c2",
            "template_name": "ecommerce_product",
            "defect_type": "incorrect_status",
            "difficulty": "medium",
            "question": "Does the badge match stock?",
            "expected_answer": "No. Displays 'Out of Stock' instead of 'In Stock'.",
            "affected_element": "Stock Availability Badge",
            "correct_value": "In Stock",
            "displayed_value": "Out of Stock",
            "screenshot_path": str(png_path),
            "model_output": {
                "status": "ok",
                "model_name": "gemini-3.5-flash-lite",
                "verdict": "no",
                "answer": "No, displays Out of Stock instead of In Stock.",
                "observed_evidence": "Badge contradicts count.",
                "latency_ms": 300.0,
            },
        },
        {
            "task_id": "amb1",
            "template_name": "analytics_dashboard",
            "defect_type": "missing_element",
            "difficulty": "hard",
            "question": "Which primary header button is missing?",
            "expected_answer": "Missing element: Export Report button.",
            "affected_element": "Export Report button",
            "correct_value": "Visible",
            "displayed_value": "Missing",
            "screenshot_path": str(png_path),
            "model_output": {
                "status": "ok",
                "model_name": "gemini-3.5-flash-lite",
                "verdict": "open",
                "answer": "A primary header action button such as Download CSV is missing.",
                "observed_evidence": "Only Schedule PDF and Share Link shown.",
                "latency_ms": 400.0,
            },
        },
        {
            "task_id": "err1",
            "template_name": "hotel_booking",
            "defect_type": "overlapping_text",
            "difficulty": "hard",
            "question": "Are any text elements visibly overlapping in the hotel header?",
            "expected_answer": "Yes. Hotel Location overlaps Hotel Name.",
            "affected_element": "Hotel Name and Location subtitle",
            "correct_value": "No overlap",
            "displayed_value": "Overlapping",
            "screenshot_path": str(png_path),
            "model_output": {
                "status": "error",
                "model_name": "gemini-3.5-flash-lite",
                "verdict": "uncertain",
                "answer": "",
                "observed_evidence": "",
                "latency_ms": 0.0,
                "error_category": "api_error",
                "error_message": "503 UNAVAILABLE",
            },
        },
    ]

    initial_report = build_evaluation_report(records, model_name="gemini-3.5-flash-lite")
    overall = initial_report["metrics"]["overall"]
    assert overall["completion_rate"] == 0.75
    assert overall["completion_rate_pct"] == 75.0
    assert overall["model_answer_accuracy"] == pytest.approx(2 / 3, abs=1e-4)
    assert overall["api_system_error_rate"] == 0.25
    assert overall["api_error_count"] == 1
    assert overall["ambiguous_count"] == 1
    assert overall["incorrect_count"] == 0

    # Blind spots must exclude API_ERROR from visual failed_tasks and report it separately.
    bs = initial_report["blind_spots"]
    assert [t["task_id"] for t in bs["failed_tasks"]] == ["amb1"]
    assert [t["task_id"] for t in bs["operational_errors"]] == ["err1"]

    # Retry ONLY the errored case; answered cases (c1, c2, amb1) must not be re-called.
    retry_client = _FakeClient(
        response_text=json.dumps(
            {
                "verdict": "yes",
                "answer": "Yes. Hotel Location visibly overlaps the Hotel Name.",
                "observed_evidence": "Subtitle overlaps heading.",
            }
        )
    )
    retried_report = retry_errored_records_in_report(
        initial_report,
        client=retry_client,
        model_name="gemini-3.5-flash-lite",
    )
    assert len(retry_client.models.calls) == 1
    assert retried_report["retry_metadata"]["retried_task_ids"] == ["err1"]
    assert retried_report["retry_metadata"]["preserved_count"] == 3
    assert retried_report["metrics"]["overall"]["completion_rate"] == 1.0
    assert retried_report["metrics"]["overall"]["api_system_error_rate"] == 0.0
    assert retried_report["metrics"]["overall"]["correct_count"] == 3
    assert retried_report["metrics"]["overall"]["ambiguous_count"] == 1
    assert retried_report["metrics"]["overall"]["model_answer_accuracy"] == 0.75


def test_dashboard_charts_axes_and_v2_report_values() -> None:
    import app
    from generator import DEFECT_TYPES, DIFFICULTY_LEVELS, TEMPLATES

    v2_path = Path("reports/benchmark_60_report_v2_20261206T094459Z.json")
    if not v2_path.exists():
        pytest.skip("v2 benchmark report not present")

    report = load_saved_report(v2_path)
    metrics = report["metrics"]

    defect_df = app._prepare_accuracy_dataframe(
        metrics["by_defect_type"],
        label_col="Defect",
        label_map=DEFECT_TYPES,
    )
    tmpl_df = app._prepare_accuracy_dataframe(
        metrics["by_template"],
        label_col="Template",
        label_map=TEMPLATES,
    )
    diff_df = app._prepare_accuracy_dataframe(
        metrics["by_difficulty"],
        label_col="Difficulty",
        label_map={k: k.title() for k in DIFFICULTY_LEVELS},
    )

    assert dict(zip(defect_df["Defect"], defect_df["Accuracy (%)"])) == {
        "Incorrect Information": 100.0,
        "Incorrect Status": 100.0,
        "Missing Element": 93.33,
        "Overlapping Text": 100.0,
    }
    assert dict(zip(tmpl_df["Template"], tmpl_df["Accuracy (%)"])) == {
        "Analytics Dashboard": 95.0,
        "E-commerce Product Page": 100.0,
        "Hotel Booking Page": 100.0,
    }
    assert dict(zip(diff_df["Difficulty"], diff_df["Accuracy (%)"])) == {
        "Easy": 100.0,
        "Medium": 100.0,
        "Hard": 95.83,
    }

    for df, col in ((defect_df, "Defect"), (tmpl_df, "Template"), (diff_df, "Difficulty")):
        chart_dict = app._build_accuracy_bar_chart(df, label_col=col).to_dict()
        for layer in chart_dict["layer"]:
            y_enc = layer["encoding"]["y"]
            x_enc = layer["encoding"]["x"]
            assert y_enc["scale"]["domain"] == [0, 100]
            assert y_enc["scale"]["nice"] is False
            assert x_enc["axis"]["labelLimit"] == 0
            assert x_enc["axis"]["labelOverlap"] is False


def test_streamlit_ui_renders_both_modules_and_verdict_styles() -> None:
    import pandas as pd
    from streamlit.testing.v1 import AppTest

    import app

    for verdict in ("CORRECT", "INCORRECT", "AMBIGUOUS", "API_ERROR", "SYSTEM_ERROR", "UNGRADED"):
        badge_html = app._verdict_badge_html(verdict, "sample detail")
        assert verdict in badge_html
        assert "st-verdict-badge" in badge_html
        assert app._style_verdict_cell(verdict) != ""

    styled = app._style_verdict_dataframe(
        pd.DataFrame({"verdict": ["CORRECT", "API_ERROR", "UNGRADED"]}),
        "verdict",
    )
    assert hasattr(styled, "to_html")

    v2_path = Path("reports/benchmark_60_report_v2_20261206T094459Z.json")
    if v2_path.exists():
        actual_model, fallback_used, _ = app._resolve_actual_report_model(load_saved_report(v2_path))
        assert actual_model == "gemini-3.5-flash-lite"
        assert fallback_used is True

    app_path = Path(__file__).resolve().parent.parent / "app.py"
    at = AppTest.from_file(app_path).run(timeout=30)
    assert len(at.exception) == 0

    markdown_blob = "\n".join(str(m.value) for m in at.markdown)
    assert "ScreenTruth AI" in markdown_blob
    assert "See the Bug. Prove the Truth." in markdown_blob
    assert "Testing Studio" in markdown_blob
    assert "Benchmark Dashboard" in markdown_blob
    assert "Real Screenshot QA" in markdown_blob
    assert "Screenshot Engine: Playwright" in markdown_blob
    assert "Vision Engine: Gemini Vision" in markdown_blob
    assert "Screenshot Input" in markdown_blob
    assert "Gemini Vision Analysis" in markdown_blob
    assert "Independent Ground-Truth Verification" in markdown_blob
    assert (
        "Accuracy & Blind-Spot Report" in markdown_blob
        or "Accuracy &amp; Blind-Spot Report" in markdown_blob
    )
    assert "Completion Rate" in markdown_blob
    assert "Model Answer Accuracy" in markdown_blob
    assert "API / System Error Rate" in markdown_blob
    if v2_path.exists():
        assert "gemini-3.5-flash-lite" in markdown_blob

    tab_labels = [t.label for t in at.tabs]
    assert tab_labels == ["Testing Studio", "Benchmark Dashboard", "Real Screenshot QA"]

    selectbox_labels = [s.label for s in at.selectbox]
    assert "Website Template" in selectbox_labels
    assert "Controlled Defect Type" in selectbox_labels
    assert "Select Report Archive" in selectbox_labels
    assert "Inspect Task Result" in selectbox_labels
    assert "Defect Focus (optional)" in selectbox_labels

    inspector_box = next(s for s in at.selectbox if s.label == "Inspect Task Result")
    if len(inspector_box.options) > 1:
        inspector_box.select(inspector_box.options[1]).run(timeout=30)
        assert len(at.exception) == 0


def test_real_screenshot_upload_mime_and_isolation(tmp_path: Path) -> None:
    import io
    from PIL import Image

    from evaluation import (
        list_saved_real_tests,
        list_saved_reports,
        load_tasks_from_dir,
        save_uploaded_real_screenshot,
    )
    from evaluation.gemini_evaluator import load_image_bytes_and_mime

    real_shots_dir = tmp_path / "real_screenshots"
    real_reports_dir = tmp_path / "real_tests"
    synth_tasks_dir = tmp_path / "synth_tasks"
    synth_reports_dir = tmp_path / "synth_reports"
    synth_tasks_dir.mkdir()
    synth_reports_dir.mkdir()

    # Valid PNG upload
    png_buf = io.BytesIO()
    Image.new("RGB", (320, 180), color=(20, 40, 80)).save(png_buf, format="PNG")
    saved_png = save_uploaded_real_screenshot(
        png_buf.getvalue(),
        "Production Checkout Page!.png",
        output_dir=real_shots_dir,
    )
    assert saved_png["image_format"] == "PNG"
    assert (saved_png["image_width"], saved_png["image_height"]) == (320, 180)
    assert Path(saved_png["screenshot_path"]).exists()
    _, detected_png_mime = load_image_bytes_and_mime(saved_png["screenshot_path"])
    assert detected_png_mime == "image/png"

    # Valid JPEG upload
    jpg_buf = io.BytesIO()
    Image.new("RGB", (400, 220), color=(90, 30, 50)).save(jpg_buf, format="JPEG")
    saved_jpg = save_uploaded_real_screenshot(
        jpg_buf.getvalue(),
        "mobile_banner.jpeg",
        output_dir=real_shots_dir,
    )
    assert saved_jpg["image_format"] == "JPEG"
    assert saved_jpg["screenshot_path"].endswith(".jpg")
    _, detected_jpg_mime = load_image_bytes_and_mime(saved_jpg["screenshot_path"])
    assert detected_jpg_mime == "image/jpeg"

    # Invalid uploads rejected cleanly
    with pytest.raises(ValueError):
        save_uploaded_real_screenshot(b"", "empty.png", output_dir=real_shots_dir)
    with pytest.raises(ValueError):
        save_uploaded_real_screenshot(b"not an image", "bad.png", output_dir=real_shots_dir)

    # Confirm complete isolation from synthetic task & report directories
    assert load_tasks_from_dir(synth_tasks_dir) == []
    assert list_saved_reports(synth_reports_dir) == []
    assert list_saved_real_tests(real_reports_dir) == []


def test_real_screenshot_evaluation_ungraded_ground_truth_and_api_error(tmp_path: Path) -> None:
    import io
    import json
    from types import SimpleNamespace
    from PIL import Image

    from evaluation import (
        create_real_test_task,
        evaluate_real_screenshot,
        list_saved_real_tests,
        load_saved_real_test,
        render_real_test_csv,
        render_real_test_markdown,
        save_real_test_record,
        save_uploaded_real_screenshot,
    )

    class _MockModels:
        def __init__(self, payloads: list[Any]) -> None:
            self._payloads = list(payloads)
            self.captured_prompts: list[str] = []

        def generate_content(self, *, model: str, contents: list[Any], config: Any) -> Any:
            self.captured_prompts.append(str(contents[0]))
            item = self._payloads.pop(0)
            if isinstance(item, Exception):
                raise item
            return SimpleNamespace(
                text=json.dumps(item),
                candidates=[],
            )

    class _MockClient:
        def __init__(self, payloads: list[Any]) -> None:
            self.models = _MockModels(payloads)

    img_buf = io.BytesIO()
    Image.new("RGB", (640, 360), color=(15, 23, 42)).save(img_buf, format="PNG")
    meta = save_uploaded_real_screenshot(
        img_buf.getvalue(),
        "real_dashboard.png",
        output_dir=tmp_path / "real_screenshots",
    )

    secret_expected = "SECRET_EXPECTED_ANSWER_TOKEN_42"
    secret_correct = "SECRET_CORRECT_VALUE_999"
    mock_client = _MockClient(
        [
            # 1. Ungraded exploratory inspection
            {
                "verdict": "open",
                "answer": "The Submit Order button is missing from the checkout card.",
                "observed_evidence": "Bottom card action row only shows Cancel.",
            },
            # 2. Custom expected answer -> CORRECT
            {
                "verdict": "no",
                "answer": "No, the Subscribe button is missing from the footer.",
                "observed_evidence": "Footer contains email input without a Subscribe button.",
            },
            # 3. Custom expected answer -> INCORRECT
            {
                "verdict": "yes",
                "answer": "Yes, the Subscribe button is visible.",
                "observed_evidence": "Button visible next to input.",
            },
            # 4. Transient 503 exhausting retries -> API_ERROR (never INCORRECT)
            RuntimeError("503 UNAVAILABLE: Temporary high demand"),
            RuntimeError("503 UNAVAILABLE: Temporary high demand"),
        ]
    )

    # Case 1: Ungraded (no ground truth provided)
    task_ungraded = create_real_test_task(
        case_id=meta["case_id"],
        screenshot_path=meta["screenshot_path"],
        question="What action buttons are visible on the checkout card?",
        app_name="Checkout Prod",
        image_width=meta["image_width"],
        image_height=meta["image_height"],
        image_format=meta["image_format"],
    )
    rec_ungraded = evaluate_real_screenshot(
        task_ungraded,
        client=mock_client,
        model_name="gemini-2.5-flash",
    )
    assert rec_ungraded["source_type"] == "real_screenshot"
    assert rec_ungraded["verification"]["evaluation_verdict"] == "UNGRADED"
    assert rec_ungraded["verification"]["ground_truth_provided"] is False
    assert rec_ungraded["verification"]["is_correct"] is None

    # Case 2: Ground truth provided -> CORRECT + isolated from prompt
    task_gt_correct = create_real_test_task(
        case_id=f"{meta['case_id']}_gt_ok",
        screenshot_path=meta["screenshot_path"],
        question="Is the Subscribe button visible in the footer?",
        defect_type="custom",
        expected_answer=f"No, the Subscribe button is missing ({secret_expected}).",
        correct_value=secret_correct,
    )
    rec_gt_correct = evaluate_real_screenshot(
        task_gt_correct,
        client=mock_client,
        model_name="gemini-2.5-flash",
    )
    assert rec_gt_correct["verification"]["evaluation_verdict"] == "CORRECT"
    assert rec_gt_correct["verification"]["ground_truth_provided"] is True

    # Verify ground truth never leaked into any prompt sent to Gemini
    for sent_prompt in mock_client.models.captured_prompts:
        assert secret_expected not in sent_prompt
        assert secret_correct not in sent_prompt

    # Case 3: Ground truth provided -> INCORRECT on contradiction
    task_gt_wrong = create_real_test_task(
        case_id=f"{meta['case_id']}_gt_bad",
        screenshot_path=meta["screenshot_path"],
        question="Is the Subscribe button visible in the footer?",
        defect_type="missing_element",
        expected_answer="No, the Subscribe button is missing.",
        affected_element="Subscribe button",
    )
    rec_gt_wrong = evaluate_real_screenshot(
        task_gt_wrong,
        client=mock_client,
        model_name="gemini-2.5-flash",
    )
    assert rec_gt_wrong["verification"]["evaluation_verdict"] == "INCORRECT"

    # Case 4: API error becomes API_ERROR (never INCORRECT/UNGRADED)
    rec_err = evaluate_real_screenshot(
        task_gt_correct,
        client=mock_client,
        model_name="gemini-2.5-flash",
        max_retries=1,
        sleep_fn=lambda _: None,
    )
    assert rec_err["verification"]["evaluation_verdict"] == "API_ERROR"
    assert rec_err["verification"]["is_error"] is True

    # Case 5: Persistence & Markdown/CSV exports in isolated reports/real_tests dir
    real_reports_dir = tmp_path / "real_tests"
    saved_path = save_real_test_record(rec_gt_correct, reports_dir=real_reports_dir)
    assert saved_path.exists()
    listed = list_saved_real_tests(real_reports_dir)
    assert listed == [saved_path]
    reloaded = load_saved_real_test(saved_path)
    assert reloaded["task_id"] == rec_gt_correct["task_id"]
    assert "Real Screenshot Test Report" in render_real_test_markdown(reloaded)
    assert "real_screenshot" in render_real_test_csv(reloaded)







