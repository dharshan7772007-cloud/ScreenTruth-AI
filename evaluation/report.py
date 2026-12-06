"""Evaluation report generation, serialization (JSON/Markdown/CSV), loading, and error retry."""

from __future__ import annotations

import csv
import io
import json
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

from evaluation.answer_checker import evaluate_and_check_record
from evaluation.blind_spot import analyze_blind_spots
from evaluation.gemini_evaluator import create_genai_client, evaluate_task
from evaluation.metrics import compute_metrics

DEFAULT_TASKS_DIR = Path("data/tasks")
DEFAULT_REPORTS_DIR = Path("reports")


def load_tasks_from_dir(tasks_dir: str | Path = DEFAULT_TASKS_DIR) -> list[dict[str, Any]]:
    """Load saved Module 1 ground-truth task JSON files sorted by task_id."""
    root = Path(tasks_dir)
    if not root.exists():
        return []

    tasks: list[dict[str, Any]] = []
    for json_path in sorted(root.glob("*.json")):
        try:
            payload = json.loads(json_path.read_text(encoding="utf-8"))
            if isinstance(payload, dict) and "task_id" in payload and "question" in payload:
                tasks.append(payload)
        except Exception:
            continue
    return tasks


def _build_strengths_weaknesses_and_limitations(
    report: dict[str, Any],
) -> dict[str, list[str]]:
    metrics = report.get("metrics", {})
    overall = metrics.get("overall", {})
    by_defect = metrics.get("by_defect_type", {})
    by_template = metrics.get("by_template", {})
    by_difficulty = metrics.get("by_difficulty", {})
    blind_spots = report.get("blind_spots", {})
    results = report.get("results", [])

    answered_cases = int(overall.get("answered_cases", overall.get("total_tasks", 0)))
    error_count = int(overall.get("error_count", 0))
    strengths: list[str] = []
    weaknesses: list[str] = []

    if answered_cases > 0:
        perfect_defects = [
            (k, v)
            for k, v in by_defect.items()
            if v.get("answered_cases", v["total"]) > 0
            and v["correct"] == v.get("answered_cases", v["total"])
        ]
        if perfect_defects:
            summary_parts = [
                f"`{k}` ({v['correct']}/{v.get('answered_cases', v['total'])} answered)"
                for k, v in perfect_defects
            ]
            strengths.append("100.0% model accuracy on answered defect categories: " + ", ".join(summary_parts) + ".")
        elif by_defect:
            best_defect, best_stats = max(
                by_defect.items(),
                key=lambda kv: (kv[1].get("model_accuracy", kv[1]["accuracy"]), kv[1].get("answered_cases", kv[1]["total"])),
            )
            strengths.append(
                f"Strongest defect category: `{best_defect}` at {best_stats.get('model_accuracy_pct', best_stats['accuracy_pct']):.1f}% "
                f"({best_stats['correct']}/{best_stats.get('answered_cases', best_stats['total'])} answered)."
            )

        perfect_templates = [
            (k, v)
            for k, v in by_template.items()
            if v.get("answered_cases", v["total"]) > 0
            and v["correct"] == v.get("answered_cases", v["total"])
        ]
        if perfect_templates:
            summary_parts = [
                f"`{k}` ({v['correct']}/{v.get('answered_cases', v['total'])} answered)"
                for k, v in perfect_templates
            ]
            strengths.append("100.0% model accuracy on answered templates: " + ", ".join(summary_parts) + ".")

        if by_difficulty:
            best_diff, diff_stats = max(
                by_difficulty.items(),
                key=lambda kv: (kv[1].get("model_accuracy", kv[1]["accuracy"]), kv[1].get("answered_cases", kv[1]["total"])),
            )
            strengths.append(
                f"Highest model accuracy by difficulty: `{best_diff}` at "
                f"{diff_stats.get('model_accuracy_pct', diff_stats['accuracy_pct']):.1f}% "
                f"({diff_stats['correct']}/{diff_stats.get('answered_cases', diff_stats['total'])} answered)."
            )

    if answered_cases == 0:
        weaknesses.append("No cases were answered due to API/system errors.")
    elif not blind_spots.get("has_failures"):
        weaknesses.append(f"No errors observed in this test set ({answered_cases} answered cases).")
    else:
        for item in blind_spots.get("weakest_defect_types", []):
            weaknesses.append(
                f"Defect `{item['defect_type']}`: {item['accuracy_pct']:.1f}% accuracy "
                f"({item['failed']}/{item['evaluated_cases']} non-passing — "
                f"{item['incorrect']} INCORRECT, {item['ambiguous']} AMBIGUOUS)."
            )
        for item in blind_spots.get("weakest_difficulties", []):
            weaknesses.append(
                f"Difficulty `{item['difficulty']}`: {item['accuracy_pct']:.1f}% accuracy "
                f"({item['failed']}/{item['evaluated_cases']} non-passing)."
            )
        for item in blind_spots.get("weakest_templates", []):
            weaknesses.append(
                f"Template `{item['template_name']}`: {item['accuracy_pct']:.1f}% accuracy "
                f"({item['failed']}/{item['evaluated_cases']} non-passing)."
            )

    limitations: list[str] = [
        "Benchmark screenshots are generated from 3 controlled HTML/CSS templates rather than arbitrary live production websites.",
        "Automated grading relies on deterministic ground-truth polarity, element keywords, and numeric/status extraction; nuanced phrasing outside expected patterns can be classified as AMBIGUOUS.",
    ]
    if error_count > 0:
        limitations.append(
            f"{error_count} task(s) experienced API_ERROR/SYSTEM_ERROR and are excluded from model visual accuracy while reflected in benchmark completion and error rates."
        )
    if overall.get("confidence_available_count", 0) == 0:
        limitations.append(
            f"Calibrated confidence is unavailable ({overall.get('confidence_definition', 'API logprobs disabled')})."
        )
    fallback_count = sum(1 for r in results if r.get("model_output", {}).get("fallback_used"))
    if fallback_count > 0:
        req = results[0].get("model_output", {}).get("requested_model", "configured model")
        used = report.get("model_name", "fallback model")
        limitations.append(
            f"Configured model `{req}` returned 404 (unavailable/deprecated); evaluation ran on fallback `{used}`."
        )

    recommendations: list[str] = []
    if blind_spots.get("has_failures"):
        top_def = blind_spots["weakest_defect_types"][0]
        recommendations.append(
            f"Investigate model failure examples in `{top_def['defect_type']}` "
            f"({top_def['failed']}/{top_def['evaluated_cases']} answered failed) and test higher-resolution cropping or targeted visual-inspection prompts."
        )
        if blind_spots.get("weakest_difficulties"):
            top_diff = blind_spots["weakest_difficulties"][0]
            recommendations.append(
                f"Focus model/prompt tuning on `{top_diff['difficulty']}` difficulty variations "
                f"(small low-contrast labels, distractor controls, and subtle numeric/overlap deltas)."
            )
    else:
        recommendations.append(
            "Expand evaluation to multi-defect screenshots, non-defect negative control pages, and real-world captured DOMs to probe upper-bound visual limits."
        )
    recommendations.append(
        "Compare multiple vision models side-by-side on the same 60-case manifest to benchmark relative accuracy and latency."
    )

    return {
        "strengths": strengths,
        "weaknesses": weaknesses,
        "limitations": limitations,
        "recommendations": recommendations,
    }


def build_evaluation_report(
    records: list[dict[str, Any]],
    *,
    model_name: str | None = None,
    metrics: dict[str, Any] | None = None,
    blind_spots: dict[str, Any] | None = None,
    retry_metadata: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Build a complete structured evaluation report dictionary."""
    verified = [
        evaluate_and_check_record(rec)
        if not isinstance(rec.get("verification"), dict)
        or (
            rec.get("model_output", {}).get("status") == "error"
            and rec["verification"].get("evaluation_verdict") not in {"API_ERROR", "SYSTEM_ERROR"}
        )
        else rec
        for rec in records
    ]
    computed_metrics = metrics if metrics is not None else compute_metrics(verified)
    computed_blind_spots = (
        blind_spots
        if blind_spots is not None
        else analyze_blind_spots(verified, metrics=computed_metrics)
    )

    inferred_model = model_name
    if not inferred_model and verified:
        inferred_model = verified[0].get("model_output", {}).get("model_name")

    report: dict[str, Any] = {
        "project": "ScreenTruth AI",
        "tagline": "See the Bug. Prove the Truth.",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "model_name": inferred_model or "unknown",
        "metrics": computed_metrics,
        "blind_spots": computed_blind_spots,
        "results": verified,
    }
    if retry_metadata is not None:
        report["retry_metadata"] = retry_metadata
    report["analysis"] = _build_strengths_weaknesses_and_limitations(report)
    return report


def retry_errored_records_in_report(
    report: dict[str, Any],
    *,
    client: Any | None = None,
    model_name: str | None = None,
    env_path: str | Path | None = None,
    base_dir: str | Path | None = None,
    max_retries: int = 4,
    base_retry_delay_s: float = 2.0,
    max_retry_delay_s: float = 60.0,
    sleep_fn: Callable[[float], None] = time.sleep,
) -> dict[str, Any]:
    """Retry ONLY API_ERROR / SYSTEM_ERROR cases in an existing report, preserving answered cases."""
    existing_results = report.get("results", [])
    errored_indices = [
        idx
        for idx, rec in enumerate(existing_results)
        if rec.get("model_output", {}).get("status") == "error"
        or rec.get("verification", {}).get("evaluation_verdict") in {"API_ERROR", "SYSTEM_ERROR"}
    ]

    active_client = client
    resolved_model = model_name or report.get("model_name")
    if active_client is None and errored_indices:
        active_client, env_model = create_genai_client(env_path=env_path)
        resolved_model = resolved_model or env_model

    updated_results: list[dict[str, Any]] = []
    retried_task_ids: list[str] = []

    for idx, rec in enumerate(existing_results):
        if idx in errored_indices:
            task_payload = {
                "task_id": rec.get("task_id"),
                "template_name": rec.get("template_name"),
                "defect_type": rec.get("defect_type"),
                "difficulty": rec.get("difficulty", "easy"),
                "layout_variant": rec.get("layout_variant", "standard"),
                "visual_variations": list(rec.get("visual_variations", [])),
                "random_seed": rec.get("random_seed"),
                "question": rec.get("question"),
                "screenshot_path": rec.get("screenshot_path"),
                "expected_answer": rec.get("expected_answer", ""),
                "affected_element": rec.get("affected_element", ""),
                "correct_value": rec.get("correct_value", ""),
                "displayed_value": rec.get("displayed_value", ""),
            }
            new_rec = evaluate_task(
                task_payload,
                client=active_client,
                model_name=resolved_model,
                env_path=env_path,
                base_dir=base_dir,
                catch_errors=True,
                max_retries=max_retries,
                base_retry_delay_s=base_retry_delay_s,
                max_retry_delay_s=max_retry_delay_s,
                sleep_fn=sleep_fn,
            )
            checked = evaluate_and_check_record(new_rec)
            updated_results.append(checked)
            retried_task_ids.append(str(rec.get("task_id")))
        else:
            # Preserve already-answered records intact without re-calling Gemini.
            updated_results.append(evaluate_and_check_record(rec) if "verification" not in rec else rec)

    retry_metadata = {
        "source_generated_at": report.get("generated_at"),
        "retried_task_ids": retried_task_ids,
        "retried_count": len(retried_task_ids),
        "preserved_count": len(existing_results) - len(retried_task_ids),
    }
    return build_evaluation_report(
        updated_results,
        model_name=resolved_model,
        retry_metadata=retry_metadata,
    )


def render_markdown_report(report: dict[str, Any]) -> str:
    """Render an evaluation report dict as a GitHub-flavored Markdown summary."""
    overall = report.get("metrics", {}).get("overall", {})
    by_defect = report.get("metrics", {}).get("by_defect_type", {})
    by_template = report.get("metrics", {}).get("by_template", {})
    by_difficulty = report.get("metrics", {}).get("by_difficulty", {})
    matrix = report.get("metrics", {}).get("matrix", {})
    blind_spots = report.get("blind_spots", {})
    analysis = report.get("analysis") or _build_strengths_weaknesses_and_limitations(report)
    results = report.get("results", [])

    total_tasks = int(overall.get("total_tasks", 0))
    answered_cases = int(overall.get("answered_cases", overall.get("successful_calls", 0)))
    error_count = int(overall.get("error_count", 0))
    api_err = int(overall.get("api_error_count", 0))
    sys_err = int(overall.get("system_error_count", 0))

    conf_display = (
        f"{overall['average_confidence']:.4f} ({overall.get('confidence_definition', '')})"
        if overall.get("average_confidence") is not None
        else overall.get("confidence_definition", "Unavailable")
    )

    lines: list[str] = [
        "# ScreenTruth AI — Vision Model Evaluation Report",
        "",
        f"> *{report.get('tagline', 'See the Bug. Prove the Truth.')}*",
        "",
        f"- **Generated At (UTC):** {report.get('generated_at', '')}",
        f"- **Model:** `{report.get('model_name', 'unknown')}`",
        f"- **Benchmark Completion Rate:** {overall.get('completion_rate_pct', 0.0):.2f}% "
        f"({answered_cases}/{total_tasks} tasks answered)",
        f"- **Model Answer Accuracy (among answered cases; AMBIGUOUS counted as not correct):** "
        f"{overall.get('model_answer_accuracy_pct', overall.get('accuracy_pct', 0.0)):.2f}% "
        f"({overall.get('correct_count', 0)}/{answered_cases})",
        f"- **API / System Error Rate:** {overall.get('api_system_error_rate_pct', 0.0):.2f}% "
        f"({error_count}/{total_tasks} — API_ERROR={api_err}, SYSTEM_ERROR={sys_err})",
        f"- **Verdict Breakdown:** CORRECT={overall.get('correct_count', 0)}, "
        f"INCORRECT={overall.get('incorrect_count', 0)}, "
        f"AMBIGUOUS={overall.get('ambiguous_count', 0)}, "
        f"API_ERROR={api_err}, SYSTEM_ERROR={sys_err}",
        f"- **Average Rubric Score (answered cases):** {overall.get('average_score', 0.0):.3f}",
        f"- **Hallucination Rate (answered cases):** {overall.get('hallucination_rate', 0.0) * 100.0:.2f}% "
        f"({overall.get('hallucination_count', 0)} task(s))",
        f"- **Average Latency (answered cases):** {overall.get('average_latency_ms', 0.0):.1f} ms "
        f"(min {overall.get('min_latency_ms', 0.0):.1f} ms, max {overall.get('max_latency_ms', 0.0):.1f} ms)",
        f"- **Calibrated Confidence:** {conf_display}",
        "",
        "## Accuracy by Defect Category",
        "",
        "| Defect Category | Total | Answered | Correct | Incorrect | Ambiguous | Errors | Model Accuracy | Avg Score | Avg Latency (ms) |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]

    for defect, stats in by_defect.items():
        lines.append(
            f"| `{defect}` | {stats['total']} | {stats.get('answered_cases', stats['total'])} | "
            f"{stats['correct']} | {stats.get('incorrect', 0)} | {stats.get('ambiguous', 0)} | "
            f"{stats.get('error_count', 0)} | {stats.get('model_accuracy_pct', stats['accuracy_pct']):.1f}% | "
            f"{stats['avg_score']:.3f} | {stats['avg_latency_ms']:.1f} |"
        )

    lines.extend(
        [
            "",
            "## Accuracy by Website Template",
            "",
            "| Template | Total | Answered | Correct | Incorrect | Ambiguous | Errors | Model Accuracy | Avg Score | Avg Latency (ms) |",
            "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
        ]
    )

    for tmpl, stats in by_template.items():
        lines.append(
            f"| `{tmpl}` | {stats['total']} | {stats.get('answered_cases', stats['total'])} | "
            f"{stats['correct']} | {stats.get('incorrect', 0)} | {stats.get('ambiguous', 0)} | "
            f"{stats.get('error_count', 0)} | {stats.get('model_accuracy_pct', stats['accuracy_pct']):.1f}% | "
            f"{stats['avg_score']:.3f} | {stats['avg_latency_ms']:.1f} |"
        )

    if by_difficulty:
        lines.extend(
            [
                "",
                "## Accuracy by Difficulty Level",
                "",
                "| Difficulty | Total | Answered | Correct | Incorrect | Ambiguous | Errors | Model Accuracy | Avg Score | Avg Latency (ms) |",
                "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
            ]
        )
        for diff, stats in by_difficulty.items():
            lines.append(
                f"| `{diff}` | {stats['total']} | {stats.get('answered_cases', stats['total'])} | "
                f"{stats['correct']} | {stats.get('incorrect', 0)} | {stats.get('ambiguous', 0)} | "
                f"{stats.get('error_count', 0)} | {stats.get('model_accuracy_pct', stats['accuracy_pct']):.1f}% | "
                f"{stats['avg_score']:.3f} | {stats['avg_latency_ms']:.1f} |"
            )

    all_defects = sorted(by_defect.keys())
    if matrix and all_defects:
        lines.extend(["", "## Template × Defect Accuracy Matrix", ""])
        header = "| Template | " + " | ".join(f"`{d}`" for d in all_defects) + " |"
        sep = "| --- | " + " | ".join("---:" for _ in all_defects) + " |"
        lines.extend([header, sep])
        for tmpl, defect_map in matrix.items():
            cells = []
            for d in all_defects:
                cell = defect_map.get(d)
                if cell:
                    ans = cell.get("answered_cases", cell["total"])
                    cells.append(f"{cell.get('model_accuracy_pct', cell['accuracy_pct']):.1f}% ({cell['correct']}/{ans})")
                else:
                    cells.append("—")
            lines.append(f"| `{tmpl}` | " + " | ".join(cells) + " |")

    lines.extend(["", "## Blind-Spot Analysis", ""])
    for insight in blind_spots.get("insights", []):
        lines.append(f"- {insight}")

    lines.extend(["", "## Observed Strengths & Weaknesses", "", "### Strengths"])
    for s in analysis.get("strengths", []):
        lines.append(f"- {s}")
    lines.extend(["", "### Weaknesses"])
    for w in analysis.get("weaknesses", []):
        lines.append(f"- {w}")

    lines.extend(["", "## Failure Examples with Screenshots", ""])
    failed_tasks = blind_spots.get("failed_tasks", [])
    if not failed_tasks:
        lines.append("No errors observed in this test set.")
    else:
        for ft in failed_tasks:
            shot_path = str(ft.get("screenshot_path", "")).replace("\\", "/")
            rel_shot = f"../{shot_path}" if shot_path and not shot_path.startswith("../") else shot_path
            lines.extend(
                [
                    f"### `{ft['task_id']}` ({ft.get('evaluation_verdict', 'INCORRECT')})",
                    f"- **Template / Defect / Difficulty:** `{ft['template_name']}` / `{ft['defect_type']}` / `{ft.get('difficulty', 'easy')}`",
                    f"- **Failure Reason:** `{ft.get('failure_reason')}`",
                    f"- **Screenshot:** `{shot_path}`",
                    f"- **Question:** {ft.get('question', '')}",
                    f"- **Expected Answer:** {ft.get('expected_answer', '')}",
                    f"- **Model Answer:** {ft.get('model_answer', '')}",
                ]
            )
            if ft.get("observed_evidence"):
                lines.append(f"- **Observed Evidence:** {ft['observed_evidence']}")
            if rel_shot:
                lines.extend(["", f"![{ft['task_id']}]({rel_shot})"])
            lines.append("")

    op_errors = blind_spots.get("operational_errors", [])
    if op_errors:
        lines.extend(["", "## Operational Errors (API_ERROR / SYSTEM_ERROR)", ""])
        for err in op_errors:
            lines.append(
                f"- `{err['task_id']}` -> `{err.get('evaluation_verdict')}` "
                f"({err.get('error_category')}): {err.get('error_message')}"
            )

    lines.extend(["", "## Limitations & Recommendations", "", "### Limitations"])
    for lim in analysis.get("limitations", []):
        lines.append(f"- {lim}")
    lines.extend(["", "### Recommendations"])
    for rec_item in analysis.get("recommendations", []):
        lines.append(f"- {rec_item}")

    lines.extend(
        [
            "",
            "## Detailed Per-Task Results",
            "",
            "| Task ID | Difficulty | Defect | Verdict | Score | Latency (ms) | Model Answer |",
            "| --- | --- | --- | :---: | ---: | ---: | --- |",
        ]
    )

    for rec in results:
        ver = rec.get("verification", {})
        out = rec.get("model_output", {})
        ans = str(out.get("answer", "") or out.get("error_message", "")).replace("\n", " ").replace("|", "\\|")
        if len(ans) > 120:
            ans = ans[:117] + "..."
        score_val = ver.get("score")
        score_str = f"{float(score_val):.2f}" if score_val is not None else "N/A"
        lines.append(
            f"| `{rec.get('task_id')}` | `{rec.get('difficulty', 'easy')}` | `{rec.get('defect_type')}` | "
            f"{ver.get('evaluation_verdict', 'PASS' if ver.get('is_correct') else 'FAIL')} | "
            f"{score_str} | "
            f"{out.get('latency_ms', 0.0):.1f} | {ans} |"
        )

    lines.append("")
    return "\n".join(lines)


def render_csv_report(report: dict[str, Any]) -> str:
    """Render per-task evaluation results as a CSV string."""
    output = io.StringIO()
    fieldnames = [
        "task_id",
        "template_name",
        "defect_type",
        "difficulty",
        "layout_variant",
        "random_seed",
        "model_name",
        "status",
        "evaluation_verdict",
        "is_correct",
        "is_ambiguous",
        "is_error",
        "score",
        "expected_polarity",
        "predicted_polarity",
        "detail_matched",
        "hallucination_detected",
        "failure_reason",
        "latency_ms",
        "confidence",
        "confidence_source",
        "question",
        "expected_answer",
        "model_answer",
        "observed_evidence",
        "screenshot_path",
    ]
    writer = csv.DictWriter(output, fieldnames=fieldnames)
    writer.writeheader()

    for rec in report.get("results", []):
        out = rec.get("model_output", {})
        ver = rec.get("verification", {})
        score_val = ver.get("score")
        writer.writerow(
            {
                "task_id": rec.get("task_id", ""),
                "template_name": rec.get("template_name", ""),
                "defect_type": rec.get("defect_type", ""),
                "difficulty": rec.get("difficulty", "easy"),
                "layout_variant": rec.get("layout_variant", "standard"),
                "random_seed": rec.get("random_seed", ""),
                "model_name": out.get("model_name", ""),
                "status": out.get("status", ""),
                "evaluation_verdict": ver.get("evaluation_verdict", ""),
                "is_correct": ver.get("is_correct", False),
                "is_ambiguous": ver.get("is_ambiguous", False),
                "is_error": ver.get("is_error", False),
                "score": "" if score_val is None else score_val,
                "expected_polarity": ver.get("expected_polarity", ""),
                "predicted_polarity": ver.get("predicted_polarity", ""),
                "detail_matched": ver.get("detail_matched", False),
                "hallucination_detected": ver.get("hallucination_detected", False),
                "failure_reason": ver.get("failure_reason", ""),
                "latency_ms": out.get("latency_ms", 0.0),
                "confidence": "" if out.get("confidence") is None else out.get("confidence"),
                "confidence_source": out.get("confidence_source", "unavailable"),
                "question": rec.get("question", ""),
                "expected_answer": rec.get("expected_answer", ""),
                "model_answer": out.get("answer", ""),
                "observed_evidence": out.get("observed_evidence", ""),
                "screenshot_path": rec.get("screenshot_path", ""),
            }
        )

    return output.getvalue()


def save_evaluation_report(
    report: dict[str, Any],
    reports_dir: str | Path = DEFAULT_REPORTS_DIR,
    prefix: str = "eval_report",
) -> dict[str, str]:
    """Persist JSON, Markdown, and CSV evaluation artifacts to reports_dir."""
    out_dir = Path(reports_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    stem = f"{prefix}_{timestamp}"

    json_path = out_dir / f"{stem}.json"
    md_path = out_dir / f"{stem}.md"
    csv_path = out_dir / f"{stem}.csv"

    json_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    md_path.write_text(render_markdown_report(report), encoding="utf-8")
    csv_path.write_text(render_csv_report(report), encoding="utf-8")

    return {
        "json_path": json_path.as_posix(),
        "markdown_path": md_path.as_posix(),
        "csv_path": csv_path.as_posix(),
    }


def list_saved_reports(reports_dir: str | Path = DEFAULT_REPORTS_DIR) -> list[Path]:
    """List saved JSON evaluation reports ordered from newest to oldest."""
    root = Path(reports_dir)
    if not root.exists():
        return []
    return sorted(
        root.glob("*.json"),
        key=lambda p: p.stat().st_mtime,
        reverse=True,
    )


def load_saved_report(report_path: str | Path) -> dict[str, Any]:
    """Load a previously saved JSON evaluation report."""
    path = Path(report_path)
    return json.loads(path.read_text(encoding="utf-8"))
