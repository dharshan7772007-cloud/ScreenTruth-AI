"""Evaluation metrics separating completion rate, model accuracy (on answered cases), and API/system error rate."""

from __future__ import annotations

from collections import defaultdict
from typing import Any

from evaluation.answer_checker import evaluate_and_check_record

_DIFFICULTY_ORDER = {"easy": 0, "medium": 1, "hard": 2}


def _ensure_verified(records: list[dict[str, Any]]) -> list[dict[str, Any]]:
    verified: list[dict[str, Any]] = []
    for rec in records:
        if "verification" in rec and isinstance(rec["verification"], dict):
            # Re-check records that have status=='error' so legacy error verdicts upgrade to API_ERROR/SYSTEM_ERROR.
            if rec.get("model_output", {}).get("status") == "error" and rec["verification"].get("evaluation_verdict") not in {"API_ERROR", "SYSTEM_ERROR"}:
                verified.append(evaluate_and_check_record(rec))
            else:
                verified.append(rec)
        else:
            verified.append(evaluate_and_check_record(rec))
    return verified


def _verdict_bucket(rec: dict[str, Any]) -> str:
    if rec.get("model_output", {}).get("status") == "error":
        ver = rec.get("verification", {})
        bucket = str(ver.get("evaluation_verdict", "")).upper()
        if bucket in {"API_ERROR", "SYSTEM_ERROR"}:
            return bucket
        return "API_ERROR"

    ver = rec["verification"]
    bucket = str(ver.get("evaluation_verdict", "")).upper()
    if bucket in {"CORRECT", "INCORRECT", "AMBIGUOUS", "API_ERROR", "SYSTEM_ERROR"}:
        return bucket
    if ver.get("is_correct"):
        return "CORRECT"
    if ver.get("is_ambiguous"):
        return "AMBIGUOUS"
    return "INCORRECT"


def _summarize_group(items: list[dict[str, Any]]) -> dict[str, Any]:
    total = len(items)
    if total == 0:
        return {
            "total": 0,
            "answered_cases": 0,
            "successful_calls": 0,
            "api_error_count": 0,
            "system_error_count": 0,
            "error_count": 0,
            "correct": 0,
            "incorrect": 0,
            "ambiguous": 0,
            "completion_rate": 0.0,
            "completion_rate_pct": 0.0,
            "model_accuracy": 0.0,
            "model_accuracy_pct": 0.0,
            "accuracy": 0.0,
            "accuracy_pct": 0.0,
            "error_rate": 0.0,
            "error_rate_pct": 0.0,
            "avg_score": 0.0,
            "avg_latency_ms": 0.0,
            "hallucination_count": 0,
        }

    buckets = [_verdict_bucket(r) for r in items]
    correct = sum(1 for b in buckets if b == "CORRECT")
    incorrect = sum(1 for b in buckets if b == "INCORRECT")
    ambiguous = sum(1 for b in buckets if b == "AMBIGUOUS")
    api_errors = sum(1 for b in buckets if b == "API_ERROR")
    system_errors = sum(1 for b in buckets if b == "SYSTEM_ERROR")
    error_count = api_errors + system_errors
    answered_cases = total - error_count

    completion_rate = answered_cases / total
    model_accuracy = (correct / answered_cases) if answered_cases > 0 else 0.0
    error_rate = error_count / total

    hallucinations = sum(
        1
        for r, b in zip(items, buckets)
        if b in {"CORRECT", "INCORRECT", "AMBIGUOUS"} and r["verification"].get("hallucination_detected")
    )
    scores = [
        float(r["verification"]["score"])
        for r, b in zip(items, buckets)
        if b in {"CORRECT", "INCORRECT", "AMBIGUOUS"} and r["verification"].get("score") is not None
    ]
    avg_score = (sum(scores) / len(scores)) if scores else 0.0

    latencies = [
        float(r["model_output"].get("latency_ms", 0.0))
        for r, b in zip(items, buckets)
        if b in {"CORRECT", "INCORRECT", "AMBIGUOUS"}
    ]
    avg_latency = (sum(latencies) / len(latencies)) if latencies else 0.0

    return {
        "total": total,
        "answered_cases": answered_cases,
        "successful_calls": answered_cases,
        "api_error_count": api_errors,
        "system_error_count": system_errors,
        "error_count": error_count,
        "correct": correct,
        "incorrect": incorrect,
        "ambiguous": ambiguous,
        "completion_rate": round(completion_rate, 4),
        "completion_rate_pct": round(completion_rate * 100.0, 2),
        "model_accuracy": round(model_accuracy, 4),
        "model_accuracy_pct": round(model_accuracy * 100.0, 2),
        "accuracy": round(model_accuracy, 4),
        "accuracy_pct": round(model_accuracy * 100.0, 2),
        "error_rate": round(error_rate, 4),
        "error_rate_pct": round(error_rate * 100.0, 2),
        "avg_score": round(avg_score, 4),
        "avg_latency_ms": round(avg_latency, 2),
        "hallucination_count": hallucinations,
    }


def compute_metrics(records: list[dict[str, Any]]) -> dict[str, Any]:
    """Compute completion rate, model accuracy on answered cases, error rate, and breakdowns."""
    verified = _ensure_verified(records)
    total = len(verified)

    if total == 0:
        return {
            "overall": {
                "total_tasks": 0,
                "answered_cases": 0,
                "successful_calls": 0,
                "api_error_count": 0,
                "system_error_count": 0,
                "error_count": 0,
                "correct_count": 0,
                "incorrect_count": 0,
                "ambiguous_count": 0,
                "completion_rate": 0.0,
                "completion_rate_pct": 0.0,
                "model_answer_accuracy": 0.0,
                "model_answer_accuracy_pct": 0.0,
                "api_system_error_rate": 0.0,
                "api_system_error_rate_pct": 0.0,
                "accuracy": 0.0,
                "accuracy_pct": 0.0,
                "evaluated_accuracy": 0.0,
                "polarity_accuracy": 0.0,
                "detail_match_rate": 0.0,
                "average_score": 0.0,
                "hallucination_count": 0,
                "hallucination_rate": 0.0,
                "average_latency_ms": 0.0,
                "min_latency_ms": 0.0,
                "max_latency_ms": 0.0,
                "average_confidence": None,
                "confidence_available_count": 0,
                "confidence_definition": "Not available (no tasks evaluated)",
            },
            "by_defect_type": {},
            "by_template": {},
            "by_difficulty": {},
            "matrix": {},
            "confusion_summary": {
                "expected_yes_pred_yes": 0,
                "expected_yes_pred_no": 0,
                "expected_no_pred_no": 0,
                "expected_no_pred_yes": 0,
                "open_question_count": 0,
                "uncertain_count": 0,
                "error_count": 0,
            },
        }

    buckets = [_verdict_bucket(r) for r in verified]
    correct_count = sum(1 for b in buckets if b == "CORRECT")
    incorrect_count = sum(1 for b in buckets if b == "INCORRECT")
    ambiguous_count = sum(1 for b in buckets if b == "AMBIGUOUS")
    api_error_count = sum(1 for b in buckets if b == "API_ERROR")
    system_error_count = sum(1 for b in buckets if b == "SYSTEM_ERROR")
    error_count = api_error_count + system_error_count
    answered_cases = total - error_count

    completion_rate = answered_cases / total
    model_answer_accuracy = (correct_count / answered_cases) if answered_cases > 0 else 0.0
    error_rate = error_count / total

    answered_records = [
        r for r, b in zip(verified, buckets) if b in {"CORRECT", "INCORRECT", "AMBIGUOUS"}
    ]
    polarity_correct_count = sum(
        1 for r in answered_records if r["verification"].get("polarity_correct")
    )
    detail_matched_count = sum(
        1 for r in answered_records if r["verification"].get("detail_matched")
    )
    hallucination_count = sum(
        1 for r in answered_records if r["verification"].get("hallucination_detected")
    )
    scores = [
        float(r["verification"]["score"])
        for r in answered_records
        if r["verification"].get("score") is not None
    ]
    avg_score = (sum(scores) / len(scores)) if scores else 0.0

    latencies = [float(r["model_output"].get("latency_ms", 0.0)) for r in answered_records]
    avg_latency = (sum(latencies) / len(latencies)) if latencies else 0.0
    min_latency = min(latencies) if latencies else 0.0
    max_latency = max(latencies) if latencies else 0.0

    confidences = [
        float(r["model_output"]["confidence"])
        for r in answered_records
        if r["model_output"].get("confidence") is not None
    ]
    avg_confidence = round(sum(confidences) / len(confidences), 4) if confidences else None
    confidence_definition = (
        "Mean token probability exp(avg_logprobs) from Gemini API"
        if confidences
        else "Unavailable (API logprobs not enabled for this model)"
    )

    by_defect_groups: dict[str, list[dict[str, Any]]] = defaultdict(list)
    by_template_groups: dict[str, list[dict[str, Any]]] = defaultdict(list)
    by_difficulty_groups: dict[str, list[dict[str, Any]]] = defaultdict(list)
    matrix_groups: dict[str, dict[str, list[dict[str, Any]]]] = defaultdict(lambda: defaultdict(list))

    confusion = {
        "expected_yes_pred_yes": 0,
        "expected_yes_pred_no": 0,
        "expected_no_pred_no": 0,
        "expected_no_pred_yes": 0,
        "open_question_count": 0,
        "uncertain_count": 0,
        "error_count": error_count,
    }

    for rec, bucket in zip(verified, buckets):
        defect = str(rec.get("defect_type", "unknown"))
        template = str(rec.get("template_name", "unknown"))
        difficulty = str(rec.get("difficulty") or "easy")
        by_defect_groups[defect].append(rec)
        by_template_groups[template].append(rec)
        by_difficulty_groups[difficulty].append(rec)
        matrix_groups[template][defect].append(rec)

        if bucket in {"API_ERROR", "SYSTEM_ERROR"}:
            continue
        exp_pol = rec["verification"].get("expected_polarity")
        pred_pol = rec["verification"].get("predicted_polarity")
        if exp_pol == "open":
            confusion["open_question_count"] += 1
        elif pred_pol == "uncertain":
            confusion["uncertain_count"] += 1
        elif exp_pol == "yes" and pred_pol == "yes":
            confusion["expected_yes_pred_yes"] += 1
        elif exp_pol == "yes" and pred_pol == "no":
            confusion["expected_yes_pred_no"] += 1
        elif exp_pol == "no" and pred_pol == "no":
            confusion["expected_no_pred_no"] += 1
        elif exp_pol == "no" and pred_pol == "yes":
            confusion["expected_no_pred_yes"] += 1

    by_defect_type = {k: _summarize_group(v) for k, v in sorted(by_defect_groups.items())}
    by_template = {k: _summarize_group(v) for k, v in sorted(by_template_groups.items())}
    by_difficulty = {
        k: _summarize_group(v)
        for k, v in sorted(
            by_difficulty_groups.items(),
            key=lambda kv: (_DIFFICULTY_ORDER.get(kv[0], 99), kv[0]),
        )
    }
    matrix = {
        tmpl: {
            defect: _summarize_group(items)
            for defect, items in sorted(defect_map.items())
        }
        for tmpl, defect_map in sorted(matrix_groups.items())
    }

    return {
        "overall": {
            "total_tasks": total,
            "answered_cases": answered_cases,
            "successful_calls": answered_cases,
            "api_error_count": api_error_count,
            "system_error_count": system_error_count,
            "error_count": error_count,
            "correct_count": correct_count,
            "incorrect_count": incorrect_count,
            "ambiguous_count": ambiguous_count,
            "completion_rate": round(completion_rate, 4),
            "completion_rate_pct": round(completion_rate * 100.0, 2),
            "model_answer_accuracy": round(model_answer_accuracy, 4),
            "model_answer_accuracy_pct": round(model_answer_accuracy * 100.0, 2),
            "api_system_error_rate": round(error_rate, 4),
            "api_system_error_rate_pct": round(error_rate * 100.0, 2),
            "accuracy": round(model_answer_accuracy, 4),
            "accuracy_pct": round(model_answer_accuracy * 100.0, 2),
            "evaluated_accuracy": round(model_answer_accuracy, 4),
            "polarity_accuracy": round((polarity_correct_count / answered_cases) if answered_cases > 0 else 0.0, 4),
            "detail_match_rate": round((detail_matched_count / answered_cases) if answered_cases > 0 else 0.0, 4),
            "average_score": round(avg_score, 4),
            "hallucination_count": hallucination_count,
            "hallucination_rate": round((hallucination_count / answered_cases) if answered_cases > 0 else 0.0, 4),
            "average_latency_ms": round(avg_latency, 2),
            "min_latency_ms": round(min_latency, 2),
            "max_latency_ms": round(max_latency, 2),
            "average_confidence": avg_confidence,
            "confidence_available_count": len(confidences),
            "confidence_definition": confidence_definition,
        },
        "by_defect_type": by_defect_type,
        "by_template": by_template,
        "by_difficulty": by_difficulty,
        "matrix": matrix,
        "confusion_summary": confusion,
    }
