"""Blind-spot detection separating genuine visual model failures from API/system errors."""

from __future__ import annotations

from collections import Counter, defaultdict
from typing import Any

from evaluation.answer_checker import evaluate_and_check_record
from evaluation.metrics import compute_metrics


def _classify_severity(accuracy: float, failed_count: int) -> str:
    if failed_count == 0:
        return "none"
    if accuracy < 0.5:
        return "critical"
    if accuracy < 0.75:
        return "high"
    if accuracy < 1.0:
        return "moderate"
    return "low"


def analyze_blind_spots(
    records: list[dict[str, Any]],
    metrics: dict[str, Any] | None = None,
    *,
    accuracy_threshold: float = 0.85,
) -> dict[str, Any]:
    """Identify observed visual model weaknesses strictly from answered cases."""
    verified = [
        rec if isinstance(rec.get("verification"), dict) else evaluate_and_check_record(rec)
        for rec in records
    ]
    computed_metrics = metrics if metrics is not None else compute_metrics(verified)
    total_tasks = len(verified)

    if total_tasks == 0:
        return {
            "has_failures": False,
            "has_blind_spots": False,
            "evaluated_cases": 0,
            "total_tasks": 0,
            "accuracy_threshold": accuracy_threshold,
            "weakest_defect_types": [],
            "weakest_templates": [],
            "weakest_difficulties": [],
            "hotspots": [],
            "failure_patterns": {},
            "failed_tasks": [],
            "operational_errors": [],
            "insights": ["No evaluated cases available to analyze."],
        }

    error_records = [
        r
        for r in verified
        if r["verification"].get("evaluation_verdict") in {"API_ERROR", "SYSTEM_ERROR"}
        or r.get("model_output", {}).get("status") == "error"
    ]
    answered_records = [r for r in verified if r not in error_records]
    answered_count = len(answered_records)

    failed_records = [
        r
        for r in answered_records
        if r["verification"].get("evaluation_verdict") in {"INCORRECT", "AMBIGUOUS"}
        and not r["verification"].get("is_correct")
    ]
    failure_reasons = Counter(
        str(r["verification"].get("failure_reason") or "unknown")
        for r in failed_records
    )

    failed_by_defect: dict[str, list[str]] = defaultdict(list)
    failed_by_template: dict[str, list[str]] = defaultdict(list)
    failed_by_difficulty: dict[str, list[str]] = defaultdict(list)
    failed_by_cell: dict[tuple[str, str], list[str]] = defaultdict(list)

    for rec in failed_records:
        tid = str(rec.get("task_id", "unknown"))
        defect = str(rec.get("defect_type", "unknown"))
        template = str(rec.get("template_name", "unknown"))
        difficulty = str(rec.get("difficulty") or "easy")
        failed_by_defect[defect].append(tid)
        failed_by_template[template].append(tid)
        failed_by_difficulty[difficulty].append(tid)
        failed_by_cell[(template, defect)].append(tid)

    weakest_defect_types: list[dict[str, Any]] = []
    for defect, stats in computed_metrics.get("by_defect_type", {}).items():
        evaluated = int(stats.get("answered_cases", stats["total"]))
        correct = int(stats["correct"])
        failed = int(stats.get("incorrect", 0)) + int(stats.get("ambiguous", 0))
        acc = float(stats.get("model_accuracy", stats["accuracy"]))
        if failed > 0:
            weakest_defect_types.append(
                {
                    "defect_type": defect,
                    "evaluated_cases": evaluated,
                    "total": int(stats["total"]),
                    "correct": correct,
                    "failed": failed,
                    "incorrect": int(stats.get("incorrect", 0)),
                    "ambiguous": int(stats.get("ambiguous", 0)),
                    "accuracy": acc,
                    "accuracy_pct": float(stats.get("model_accuracy_pct", stats["accuracy_pct"])),
                    "hallucination_count": int(stats["hallucination_count"]),
                    "severity": _classify_severity(acc, failed),
                    "failed_task_ids": failed_by_defect.get(defect, []),
                }
            )
    weakest_defect_types.sort(key=lambda x: (x["accuracy"], -x["failed"], x["defect_type"]))

    weakest_templates: list[dict[str, Any]] = []
    for template, stats in computed_metrics.get("by_template", {}).items():
        evaluated = int(stats.get("answered_cases", stats["total"]))
        correct = int(stats["correct"])
        failed = int(stats.get("incorrect", 0)) + int(stats.get("ambiguous", 0))
        acc = float(stats.get("model_accuracy", stats["accuracy"]))
        if failed > 0:
            weakest_templates.append(
                {
                    "template_name": template,
                    "evaluated_cases": evaluated,
                    "total": int(stats["total"]),
                    "correct": correct,
                    "failed": failed,
                    "incorrect": int(stats.get("incorrect", 0)),
                    "ambiguous": int(stats.get("ambiguous", 0)),
                    "accuracy": acc,
                    "accuracy_pct": float(stats.get("model_accuracy_pct", stats["accuracy_pct"])),
                    "hallucination_count": int(stats["hallucination_count"]),
                    "severity": _classify_severity(acc, failed),
                    "failed_task_ids": failed_by_template.get(template, []),
                }
            )
    weakest_templates.sort(key=lambda x: (x["accuracy"], -x["failed"], x["template_name"]))

    weakest_difficulties: list[dict[str, Any]] = []
    for diff, stats in computed_metrics.get("by_difficulty", {}).items():
        evaluated = int(stats.get("answered_cases", stats["total"]))
        correct = int(stats["correct"])
        failed = int(stats.get("incorrect", 0)) + int(stats.get("ambiguous", 0))
        acc = float(stats.get("model_accuracy", stats["accuracy"]))
        if failed > 0:
            weakest_difficulties.append(
                {
                    "difficulty": diff,
                    "evaluated_cases": evaluated,
                    "total": int(stats["total"]),
                    "correct": correct,
                    "failed": failed,
                    "incorrect": int(stats.get("incorrect", 0)),
                    "ambiguous": int(stats.get("ambiguous", 0)),
                    "accuracy": acc,
                    "accuracy_pct": float(stats.get("model_accuracy_pct", stats["accuracy_pct"])),
                    "severity": _classify_severity(acc, failed),
                    "failed_task_ids": failed_by_difficulty.get(diff, []),
                }
            )
    weakest_difficulties.sort(key=lambda x: (x["accuracy"], -x["failed"], x["difficulty"]))

    hotspots: list[dict[str, Any]] = []
    for template, defect_map in computed_metrics.get("matrix", {}).items():
        for defect, stats in defect_map.items():
            evaluated = int(stats.get("answered_cases", stats["total"]))
            correct = int(stats["correct"])
            failed = int(stats.get("incorrect", 0)) + int(stats.get("ambiguous", 0))
            acc = float(stats.get("model_accuracy", stats["accuracy"]))
            if failed > 0:
                hotspots.append(
                    {
                        "template_name": template,
                        "defect_type": defect,
                        "evaluated_cases": evaluated,
                        "total": int(stats["total"]),
                        "correct": correct,
                        "failed": failed,
                        "accuracy": acc,
                        "accuracy_pct": float(stats.get("model_accuracy_pct", stats["accuracy_pct"])),
                        "severity": _classify_severity(acc, failed),
                        "failed_task_ids": failed_by_cell.get((template, defect), []),
                    }
                )
    hotspots.sort(key=lambda x: (x["accuracy"], -x["failed"], x["template_name"], x["defect_type"]))

    failed_tasks_summary = [
        {
            "task_id": r.get("task_id"),
            "template_name": r.get("template_name"),
            "defect_type": r.get("defect_type"),
            "difficulty": r.get("difficulty", "easy"),
            "screenshot_path": r.get("screenshot_path", ""),
            "question": r.get("question"),
            "expected_answer": r.get("expected_answer"),
            "model_answer": r.get("model_output", {}).get("answer", ""),
            "observed_evidence": r.get("model_output", {}).get("observed_evidence", ""),
            "evaluation_verdict": r["verification"].get("evaluation_verdict", "INCORRECT"),
            "predicted_polarity": r["verification"].get("predicted_polarity"),
            "expected_polarity": r["verification"].get("expected_polarity"),
            "failure_reason": r["verification"].get("failure_reason"),
            "hallucination_detected": r["verification"].get("hallucination_detected"),
        }
        for r in failed_records
    ]

    operational_errors_summary = [
        {
            "task_id": r.get("task_id"),
            "template_name": r.get("template_name"),
            "defect_type": r.get("defect_type"),
            "difficulty": r.get("difficulty", "easy"),
            "evaluation_verdict": r["verification"].get("evaluation_verdict", "API_ERROR"),
            "error_category": r.get("model_output", {}).get("error_category") or r["verification"].get("failure_reason"),
            "error_message": r.get("model_output", {}).get("error_message", ""),
        }
        for r in error_records
    ]

    insights: list[str] = []
    if answered_count == 0:
        insights.append(
            f"No cases were successfully answered across {total_tasks} attempted tasks "
            f"({len(error_records)} API/system error(s))."
        )
    elif not failed_records:
        insights.append(
            f"No errors observed in this test set ({answered_count} answered cases, 100.0% model answer accuracy)."
        )
    else:
        top_defect = weakest_defect_types[0]
        insights.append(
            f"Weakest defect category: '{top_defect['defect_type']}' at "
            f"{top_defect['accuracy_pct']:.1f}% accuracy ({top_defect['failed']}/{top_defect['evaluated_cases']} "
            f"non-passing across {top_defect['evaluated_cases']} answered cases; severity: {top_defect['severity']})."
        )
        if weakest_difficulties:
            top_diff = weakest_difficulties[0]
            insights.append(
                f"Weakest difficulty tier: '{top_diff['difficulty']}' at "
                f"{top_diff['accuracy_pct']:.1f}% accuracy ({top_diff['failed']}/{top_diff['evaluated_cases']} "
                f"non-passing across {top_diff['evaluated_cases']} answered cases)."
            )
        if weakest_templates:
            top_tmpl = weakest_templates[0]
            insights.append(
                f"Weakest website template: '{top_tmpl['template_name']}' at "
                f"{top_tmpl['accuracy_pct']:.1f}% accuracy ({top_tmpl['failed']}/{top_tmpl['evaluated_cases']} "
                f"non-passing across {top_tmpl['evaluated_cases']} answered cases)."
            )
        if hotspots:
            top_hot = hotspots[0]
            insights.append(
                f"Top template × defect hotspot: {top_hot['template_name']} × {top_hot['defect_type']} "
                f"({top_hot['accuracy_pct']:.1f}% accuracy, {top_hot['failed']}/{top_hot['evaluated_cases']} "
                f"non-passing across {top_hot['evaluated_cases']} answered cases)."
            )
        ambiguous_total = sum(
            1 for r in failed_records if r["verification"].get("evaluation_verdict") == "AMBIGUOUS"
        )
        incorrect_total = len(failed_records) - ambiguous_total
        insights.append(
            f"Visual model non-passing breakdown across {answered_count} answered cases: "
            f"{incorrect_total} INCORRECT, {ambiguous_total} AMBIGUOUS."
        )
        if failure_reasons:
            dominant_reason, count = failure_reasons.most_common(1)[0]
            insights.append(
                f"Most frequent visual failure mode: '{dominant_reason}' ({count}/{answered_count} answered cases)."
            )

    if error_records:
        insights.append(
            f"Operational errors excluded from model visual accuracy: {len(error_records)}/{total_tasks} case(s) "
            f"(API_ERROR / SYSTEM_ERROR)."
        )

    return {
        "has_failures": bool(failed_records),
        "has_blind_spots": bool(failed_records),
        "evaluated_cases": answered_count,
        "total_tasks": total_tasks,
        "accuracy_threshold": accuracy_threshold,
        "weakest_defect_types": weakest_defect_types,
        "weakest_templates": weakest_templates,
        "weakest_difficulties": weakest_difficulties,
        "hotspots": hotspots,
        "failure_patterns": dict(failure_reasons),
        "failed_tasks": failed_tasks_summary,
        "operational_errors": operational_errors_summary,
        "insights": insights,
    }
