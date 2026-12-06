"""Real screenshot upload, persistence, evaluation, and isolated reporting."""

from __future__ import annotations

import csv
import io
import json
import re
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

from PIL import Image

from evaluation.answer_checker import (
    check_answer,
    extract_expected_polarity,
    extract_numeric_values,
    extract_predicted_polarity,
)
from evaluation.gemini_evaluator import evaluate_task

DEFAULT_REAL_SCREENSHOTS_DIR = Path("data/real_screenshots")
DEFAULT_REAL_REPORTS_DIR = Path("reports/real_tests")
SUPPORTED_REAL_IMAGE_EXTENSIONS = {".png", ".jpg", ".jpeg", ".webp"}

_KNOWN_DEFECT_CATEGORIES = {
    "missing_element",
    "incorrect_information",
    "overlapping_text",
    "incorrect_status",
}

_FORMAT_TO_EXT = {
    "PNG": ".png",
    "JPEG": ".jpg",
    "JPG": ".jpg",
    "WEBP": ".webp",
}

_STOPWORDS = {
    "the",
    "and",
    "for",
    "are",
    "was",
    "were",
    "with",
    "that",
    "this",
    "from",
    "have",
    "has",
    "not",
    "yes",
    "but",
    "should",
    "instead",
    "page",
    "screen",
    "screenshot",
    "visible",
    "shown",
    "displayed",
}


def ensure_real_testing_dirs(
    screenshots_dir: str | Path = DEFAULT_REAL_SCREENSHOTS_DIR,
    reports_dir: str | Path = DEFAULT_REAL_REPORTS_DIR,
) -> tuple[Path, Path]:
    """Create isolated directories for real screenshot uploads and reports."""
    shots = Path(screenshots_dir)
    reps = Path(reports_dir)
    shots.mkdir(parents=True, exist_ok=True)
    reps.mkdir(parents=True, exist_ok=True)
    return shots, reps


def _sanitize_stem(filename: str) -> str:
    stem = Path(filename or "screenshot").stem
    cleaned = re.sub(r"[^a-zA-Z0-9_-]+", "_", stem).strip("_").lower()
    return cleaned[:48] or "screenshot"


def save_uploaded_real_screenshot(
    uploaded_bytes: bytes,
    original_filename: str,
    *,
    output_dir: str | Path = DEFAULT_REAL_SCREENSHOTS_DIR,
) -> dict[str, Any]:
    """Validate and persist an uploaded real screenshot cleanly outside synthetic tasks."""
    if not uploaded_bytes:
        raise ValueError("Uploaded screenshot file is empty.")

    try:
        with Image.open(io.BytesIO(uploaded_bytes)) as img:
            img_format = (img.format or "").upper()
            width, height = img.size
            img.verify()
    except Exception as exc:
        raise ValueError(f"Uploaded file '{original_filename}' is not a valid image: {exc}") from exc

    ext = _FORMAT_TO_EXT.get(img_format)
    payload_bytes = uploaded_bytes
    if ext is None:
        # Convert uncommon Pillow-readable formats into PNG for consistent rendering & API submission.
        with Image.open(io.BytesIO(uploaded_bytes)) as img:
            converted = img.convert("RGBA" if "A" in img.getbands() else "RGB")
            buf = io.BytesIO()
            converted.save(buf, format="PNG")
            payload_bytes = buf.getvalue()
            ext = ".png"
            img_format = "PNG"

    shots_dir = Path(output_dir)
    shots_dir.mkdir(parents=True, exist_ok=True)

    safe_stem = _sanitize_stem(original_filename)
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    case_id = f"real_{safe_stem}_{timestamp}"
    target_path = shots_dir / f"{case_id}{ext}"
    suffix_idx = 1
    while target_path.exists():
        case_id = f"real_{safe_stem}_{timestamp}_{suffix_idx}"
        target_path = shots_dir / f"{case_id}{ext}"
        suffix_idx += 1

    target_path.write_bytes(payload_bytes)
    return {
        "case_id": case_id,
        "screenshot_path": target_path.as_posix(),
        "original_filename": original_filename,
        "image_format": img_format,
        "image_width": int(width),
        "image_height": int(height),
    }


def create_real_test_task(
    *,
    case_id: str,
    screenshot_path: str | Path,
    question: str,
    original_filename: str = "",
    app_name: str = "",
    defect_type: str = "custom",
    expected_answer: str = "",
    affected_element: str = "",
    correct_value: str = "",
    displayed_value: str = "",
    image_width: int = 0,
    image_height: int = 0,
    image_format: str = "PNG",
) -> dict[str, Any]:
    """Construct an isolated real-screenshot evaluation task record."""
    clean_question = (question or "").strip()
    if not clean_question:
        raise ValueError("A visual inspection question is required.")

    clean_defect = (defect_type or "custom").strip() or "custom"
    clean_app = (app_name or "").strip() or "Uploaded Screenshot"

    return {
        "source_type": "real_screenshot",
        "task_id": case_id,
        "template_name": "real_upload",
        "app_name": clean_app,
        "defect_type": clean_defect,
        "difficulty": "real",
        "layout_variant": clean_app,
        "visual_variations": [],
        "random_seed": None,
        "question": clean_question,
        "screenshot_path": Path(screenshot_path).as_posix(),
        "original_filename": original_filename or Path(screenshot_path).name,
        "image_width": int(image_width),
        "image_height": int(image_height),
        "image_format": str(image_format),
        "expected_answer": (expected_answer or "").strip(),
        "affected_element": (affected_element or "").strip(),
        "correct_value": (correct_value or "").strip(),
        "displayed_value": (displayed_value or "").strip(),
    }


def _extract_content_tokens(text: str) -> set[str]:
    tokens = {
        tok
        for tok in re.findall(r"[a-z0-9]+", (text or "").lower())
        if len(tok) >= 3 and tok not in _STOPWORDS
    }
    return tokens


def verify_real_screenshot_answer(
    task: dict[str, Any],
    model_response: dict[str, Any],
) -> dict[str, Any]:
    """Verify a real-screenshot model response with optional user ground truth.

    Reuses answer_checker rules when structured ground truth is provided, grades
    custom expected answers cleanly, and marks ungraded exploratory runs as
    UNGRADED (while preserving API_ERROR / SYSTEM_ERROR semantics).
    """
    expected_answer = str(task.get("expected_answer", "")).strip()
    ground_truth_provided = bool(expected_answer)
    defect_type = str(task.get("defect_type", "custom")).strip()

    if model_response.get("status") == "error":
        checked = check_answer(task, model_response)
        checked["ground_truth_provided"] = ground_truth_provided
        return checked

    if not ground_truth_provided:
        predicted_polarity = extract_predicted_polarity(model_response)
        answer_text = str(model_response.get("answer", "")).strip()
        evidence_text = str(model_response.get("observed_evidence", "")).strip()
        combined = f"{answer_text} {evidence_text}".strip()
        return {
            "evaluation_verdict": "UNGRADED",
            "ground_truth_provided": False,
            "is_correct": None,
            "is_ambiguous": predicted_polarity == "uncertain" or not combined,
            "is_error": False,
            "polarity_correct": None,
            "score": None,
            "expected_polarity": "ungraded",
            "predicted_polarity": predicted_polarity,
            "detail_matched": None,
            "hallucination_detected": False,
            "failure_reason": None if combined else "empty_response",
            "matched_evidence": ["visual_response_recorded"] if combined else [],
            "missing_evidence": [],
            "notes": "Exploratory real screenshot inspection (no ground-truth expected answer provided).",
        }

    has_structured_fields = any(
        str(task.get(k, "")).strip()
        for k in ("affected_element", "correct_value", "displayed_value")
    )
    if defect_type in _KNOWN_DEFECT_CATEGORIES and has_structured_fields:
        checked = check_answer(task, model_response)
        checked["ground_truth_provided"] = True
        return checked

    expected_polarity = extract_expected_polarity(expected_answer)
    predicted_polarity = extract_predicted_polarity(model_response)
    answer_text = str(model_response.get("answer", "")).strip()
    evidence_text = str(model_response.get("observed_evidence", "")).strip()
    combined_text = f"{answer_text} {evidence_text}".strip()

    if not combined_text or predicted_polarity == "uncertain":
        return {
            "evaluation_verdict": "AMBIGUOUS",
            "ground_truth_provided": True,
            "is_correct": False,
            "is_ambiguous": True,
            "is_error": False,
            "polarity_correct": False,
            "score": 0.0,
            "expected_polarity": expected_polarity,
            "predicted_polarity": predicted_polarity,
            "detail_matched": False,
            "hallucination_detected": False,
            "failure_reason": "uncertain_or_empty_response",
            "matched_evidence": [],
            "missing_evidence": ["clear_visual_answer"],
            "notes": "Model returned an uncertain or empty response.",
        }

    if expected_polarity in {"yes", "no"} and predicted_polarity in {"yes", "no"}:
        if predicted_polarity != expected_polarity:
            return {
                "evaluation_verdict": "INCORRECT",
                "ground_truth_provided": True,
                "is_correct": False,
                "is_ambiguous": False,
                "is_error": False,
                "polarity_correct": False,
                "score": 0.0,
                "expected_polarity": expected_polarity,
                "predicted_polarity": predicted_polarity,
                "detail_matched": False,
                "hallucination_detected": False,
                "failure_reason": "polarity_mismatch",
                "matched_evidence": [],
                "missing_evidence": [f"expected_polarity:{expected_polarity}"],
                "notes": f"Predicted '{predicted_polarity}' contradicted expected '{expected_polarity}'.",
            }

    expected_nums = extract_numeric_values(expected_answer)
    response_nums = extract_numeric_values(combined_text)
    matched_nums = [
        val for val in expected_nums if any(abs(val - cand) <= 0.01 for cand in response_nums)
    ]

    expected_tokens = _extract_content_tokens(expected_answer)
    response_tokens = _extract_content_tokens(combined_text)
    matched_tokens = sorted(expected_tokens & response_tokens)
    token_recall = (len(matched_tokens) / len(expected_tokens)) if expected_tokens else 1.0

    matched_evidence: list[str] = []
    missing_evidence: list[str] = []
    if expected_polarity in {"yes", "no"} and predicted_polarity == expected_polarity:
        matched_evidence.append(f"polarity:{expected_polarity}")
    if matched_nums:
        matched_evidence.append(f"numbers:{','.join(str(n) for n in matched_nums)}")
    if matched_tokens:
        matched_evidence.append(f"keywords:{','.join(matched_tokens[:6])}")

    if expected_nums and not matched_nums and response_nums:
        return {
            "evaluation_verdict": "INCORRECT",
            "ground_truth_provided": True,
            "is_correct": False,
            "is_ambiguous": False,
            "is_error": False,
            "polarity_correct": expected_polarity == "open" or predicted_polarity == expected_polarity,
            "score": 0.25,
            "expected_polarity": expected_polarity,
            "predicted_polarity": predicted_polarity,
            "detail_matched": False,
            "hallucination_detected": True,
            "failure_reason": "expected_values_not_matched",
            "matched_evidence": matched_evidence,
            "missing_evidence": [f"expected_number:{n}" for n in expected_nums],
            "notes": "Model cited numeric values that did not match the expected answer.",
        }

    polarity_ok = expected_polarity == "open" or predicted_polarity == expected_polarity
    binary_grounded = (
        expected_polarity in {"yes", "no"}
        and predicted_polarity == expected_polarity
        and (len(matched_tokens) >= 2 or bool(matched_nums))
    )
    if polarity_ok and (
        (not expected_tokens and not expected_nums)
        or token_recall >= 0.45
        or bool(matched_nums)
        or binary_grounded
    ):
        return {
            "evaluation_verdict": "CORRECT",
            "ground_truth_provided": True,
            "is_correct": True,
            "is_ambiguous": False,
            "is_error": False,
            "polarity_correct": True,
            "score": 1.0,
            "expected_polarity": expected_polarity,
            "predicted_polarity": predicted_polarity,
            "detail_matched": True,
            "hallucination_detected": False,
            "failure_reason": None,
            "matched_evidence": matched_evidence or ["polarity_and_content_matched"],
            "missing_evidence": [],
            "notes": "Verified real-screenshot response against user-supplied expected answer.",
        }

    missing_tokens = sorted(expected_tokens - response_tokens)[:6]
    if missing_tokens:
        missing_evidence.append(f"expected_keywords:{','.join(missing_tokens)}")
    return {
        "evaluation_verdict": "AMBIGUOUS",
        "ground_truth_provided": True,
        "is_correct": False,
        "is_ambiguous": True,
        "is_error": False,
        "polarity_correct": polarity_ok,
        "score": round(0.5 * token_recall, 2),
        "expected_polarity": expected_polarity,
        "predicted_polarity": predicted_polarity,
        "detail_matched": False,
        "hallucination_detected": False,
        "failure_reason": "partial_or_unverified_match",
        "matched_evidence": matched_evidence,
        "missing_evidence": missing_evidence or ["expected_detail"],
        "notes": "Response did not contain enough matching details from the expected answer.",
    }


def evaluate_real_screenshot(
    task: dict[str, Any],
    *,
    client: Any | None = None,
    model_name: str | None = None,
    env_path: str | Path | None = None,
    base_dir: str | Path | None = None,
    catch_errors: bool = True,
    max_retries: int = 4,
    max_rate_limit_retries: int | None = None,
    base_retry_delay_s: float = 2.0,
    max_retry_delay_s: float = 60.0,
    sleep_fn: Callable[[float], None] = time.sleep,
) -> dict[str, Any]:
    """Run Gemini Vision on a real screenshot task without leaking ground truth."""
    raw_record = evaluate_task(
        task,
        client=client,
        model_name=model_name,
        env_path=env_path,
        base_dir=base_dir,
        catch_errors=catch_errors,
        max_retries=max_retries,
        max_rate_limit_retries=max_rate_limit_retries,
        base_retry_delay_s=base_retry_delay_s,
        max_retry_delay_s=max_retry_delay_s,
        sleep_fn=sleep_fn,
    )
    verification = verify_real_screenshot_answer(task, raw_record["model_output"])
    enriched = dict(raw_record)
    enriched["record_type"] = "real_screenshot_evaluation"
    enriched["source_type"] = "real_screenshot"
    enriched["app_name"] = task.get("app_name", "Uploaded Screenshot")
    enriched["original_filename"] = task.get("original_filename", "")
    enriched["image_width"] = task.get("image_width", 0)
    enriched["image_height"] = task.get("image_height", 0)
    enriched["image_format"] = task.get("image_format", "PNG")
    enriched["evaluated_at"] = datetime.now(timezone.utc).isoformat()
    enriched["verification"] = verification
    return enriched


def render_real_test_markdown(record: dict[str, Any]) -> str:
    """Render a real screenshot evaluation record as Markdown."""
    out = record.get("model_output", {})
    ver = record.get("verification", {})
    score_val = ver.get("score")
    score_str = f"{float(score_val):.2f}" if score_val is not None else "N/A (Ungraded)"
    lines = [
        "# ScreenTruth AI — Real Screenshot Test Report",
        "",
        f"- **Case ID:** `{record.get('task_id', '')}`",
        f"- **Evaluated At (UTC):** {record.get('evaluated_at', '')}",
        f"- **Source Type:** `{record.get('source_type', 'real_screenshot')}`",
        f"- **Page / App Name:** {record.get('app_name', 'Uploaded Screenshot')}",
        f"- **Original File:** `{record.get('original_filename', '')}` ({record.get('image_width', 0)}×{record.get('image_height', 0)} {record.get('image_format', '')})",
        f"- **Model:** `{out.get('model_name', 'unknown')}`",
        f"- **Defect Focus:** `{record.get('defect_type', 'custom')}`",
        f"- **Latency:** {out.get('latency_ms', 0.0):.1f} ms",
        f"- **Evaluation Verdict:** `{ver.get('evaluation_verdict', 'UNGRADED')}` (Score: {score_str})",
        "",
        "## Visual Inspection",
        "",
        f"**Question:** {record.get('question', '')}",
        "",
        f"**Model Verdict Flag:** `{out.get('verdict', 'uncertain')}`",
        "",
        f"**Gemini Answer:** {out.get('answer') or out.get('error_message') or ''}",
        "",
        f"**Observed Evidence:** {out.get('observed_evidence', '')}",
        "",
    ]
    if record.get("expected_answer"):
        lines.extend(
            [
                "## Ground-Truth Verification",
                "",
                f"- **Expected Answer:** {record.get('expected_answer', '')}",
                f"- **Matched Evidence:** {', '.join(ver.get('matched_evidence', [])) or 'none'}",
                f"- **Missing Evidence:** {', '.join(ver.get('missing_evidence', [])) or 'none'}",
                f"- **Notes:** {ver.get('notes', '')}",
                "",
            ]
        )
    return "\n".join(lines)


def render_real_test_csv(record: dict[str, Any]) -> str:
    """Render a real screenshot evaluation record as single-row CSV."""
    output = io.StringIO()
    fieldnames = [
        "task_id",
        "source_type",
        "evaluated_at",
        "app_name",
        "original_filename",
        "defect_type",
        "model_name",
        "status",
        "evaluation_verdict",
        "ground_truth_provided",
        "score",
        "model_verdict_flag",
        "latency_ms",
        "question",
        "expected_answer",
        "model_answer",
        "observed_evidence",
        "screenshot_path",
    ]
    writer = csv.DictWriter(output, fieldnames=fieldnames)
    writer.writeheader()
    out = record.get("model_output", {})
    ver = record.get("verification", {})
    score_val = ver.get("score")
    writer.writerow(
        {
            "task_id": record.get("task_id", ""),
            "source_type": record.get("source_type", "real_screenshot"),
            "evaluated_at": record.get("evaluated_at", ""),
            "app_name": record.get("app_name", ""),
            "original_filename": record.get("original_filename", ""),
            "defect_type": record.get("defect_type", "custom"),
            "model_name": out.get("model_name", ""),
            "status": out.get("status", ""),
            "evaluation_verdict": ver.get("evaluation_verdict", "UNGRADED"),
            "ground_truth_provided": ver.get("ground_truth_provided", False),
            "score": "" if score_val is None else score_val,
            "model_verdict_flag": out.get("verdict", ""),
            "latency_ms": out.get("latency_ms", 0.0),
            "question": record.get("question", ""),
            "expected_answer": record.get("expected_answer", ""),
            "model_answer": out.get("answer") or out.get("error_message") or "",
            "observed_evidence": out.get("observed_evidence", ""),
            "screenshot_path": record.get("screenshot_path", ""),
        }
    )
    return output.getvalue()


def save_real_test_record(
    record: dict[str, Any],
    reports_dir: str | Path = DEFAULT_REAL_REPORTS_DIR,
) -> Path:
    """Persist a real screenshot evaluation record cleanly outside synthetic reports."""
    out_dir = Path(reports_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    safe_id = _sanitize_stem(str(record.get("task_id", "case")))
    target = out_dir / f"real_eval_{timestamp}_{safe_id}.json"
    idx = 1
    while target.exists():
        target = out_dir / f"real_eval_{timestamp}_{safe_id}_{idx}.json"
        idx += 1
    target.write_text(json.dumps(record, indent=2), encoding="utf-8")
    return target


def list_saved_real_tests(reports_dir: str | Path = DEFAULT_REAL_REPORTS_DIR) -> list[Path]:
    """List saved real screenshot JSON evaluation records from newest to oldest."""
    root = Path(reports_dir)
    if not root.exists():
        return []
    return sorted(root.glob("*.json"), key=lambda p: p.stat().st_mtime, reverse=True)


def load_saved_real_test(report_path: str | Path) -> dict[str, Any]:
    """Load a saved real screenshot evaluation JSON record."""
    return json.loads(Path(report_path).read_text(encoding="utf-8"))
