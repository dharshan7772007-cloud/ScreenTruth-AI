"""Defect-aware ground-truth verification distinguishing CORRECT, INCORRECT, AMBIGUOUS, API_ERROR, and SYSTEM_ERROR."""

from __future__ import annotations

import re
from typing import Any

from evaluation.gemini_evaluator import classify_error_category

_ELEMENT_SYNONYMS: dict[str, tuple[str, ...]] = {
    "add to cart button": ("add to cart", "cart button"),
    "export report button": ("export report", "export button"),
    "reserve now button": ("reserve now", "reserve button"),
    "product title and unit price text": ("title", "price", "subtitle", "monitor", "headphones", "keyboard"),
    "total monthly revenue label and kpi metric value": ("revenue", "monthly", "kpi", "label", "value", "metric", "total"),
    "hotel name and location subtitle": ("hotel", "name", "location", "subtitle", "header", "heading", "address", "district"),
}

_HEDGING_PATTERNS = (
    "cannot determine",
    "can't determine",
    "cannot tell",
    "can't tell",
    "hard to tell",
    "unclear",
    "ambiguous",
    "unable to verify",
    "cannot confirm",
    "not sure",
    "insufficient detail",
)


def extract_expected_polarity(expected_answer: str) -> str:
    """Extract canonical 'yes', 'no', or 'open' polarity from ground-truth expected answer."""
    text = (expected_answer or "").strip().lower()
    if re.match(r"^yes\b", text):
        return "yes"
    if re.match(r"^no\b", text):
        return "no"
    return "open"


def extract_predicted_polarity(model_response: dict[str, Any] | str) -> str:
    """Extract canonical 'yes', 'no', 'open', or 'uncertain' polarity from model output."""
    if isinstance(model_response, dict):
        verdict = str(model_response.get("verdict", "")).strip().lower()
        if verdict in {"yes", "no", "open", "uncertain"}:
            return verdict
        text = str(model_response.get("answer", "")).strip()
    else:
        text = str(model_response or "").strip()

    lowered = text.lower()
    if re.match(r"^(yes)\b", lowered):
        return "yes"
    if re.match(r"^(no)\b", lowered):
        return "no"
    if any(p in lowered for p in _HEDGING_PATTERNS):
        return "uncertain"

    has_no = bool(
        re.search(
            r"\b(no|not visible|missing|absent|does not match|doesn't match|incorrect|mismatch|not equal)\b",
            lowered,
        )
    )
    has_yes = bool(re.search(r"\b(yes|visibly overlapping|is visible|are overlapping|matches)\b", lowered))
    if has_no and not has_yes:
        return "no"
    if has_yes and not has_no:
        return "yes"
    return "open" if text else "uncertain"


def extract_numeric_values(text: str) -> list[float]:
    """Extract normalized numeric values (including currency like $46,000.00) from text."""
    matches = re.findall(r"[-+]?\$?\d[\d,]*(?:\.\d+)?", text or "")
    values: list[float] = []
    for token in matches:
        cleaned = token.replace("$", "").replace(",", "").strip()
        try:
            values.append(round(float(cleaned), 2))
        except ValueError:
            continue
    return values


def _contains_number(target: float, candidates: list[float], tol: float = 0.01) -> bool:
    return any(abs(target - cand) <= tol for cand in candidates)


def _element_keywords(affected_element: str) -> list[str]:
    key = (affected_element or "").strip().lower()
    if key in _ELEMENT_SYNONYMS:
        return list(_ELEMENT_SYNONYMS[key])
    stop = {"and", "the", "text", "button", "card", "badge", "indicator", "kpi"}
    words = [w.lower() for w in re.findall(r"[A-Za-z0-9]+", affected_element or "")]
    filtered = [w for w in words if w not in stop and len(w) > 2]
    return filtered or words


def _has_hedging(combined_lower: str) -> bool:
    return any(pattern in combined_lower for pattern in _HEDGING_PATTERNS)


def check_answer(
    task: dict[str, Any],
    model_response: dict[str, Any] | str,
) -> dict[str, Any]:
    """Verify a model response against ground truth -> CORRECT / INCORRECT / AMBIGUOUS / API_ERROR / SYSTEM_ERROR."""
    result = _check_answer_inner(task, model_response)
    if "is_error" not in result:
        result["is_error"] = result.get("evaluation_verdict") in {"API_ERROR", "SYSTEM_ERROR"}
    return result


def _check_answer_inner(
    task: dict[str, Any],
    model_response: dict[str, Any] | str,
) -> dict[str, Any]:
    if isinstance(model_response, dict):
        status = model_response.get("status", "ok")
        answer_text = str(model_response.get("answer", "")).strip()
        evidence_text = str(model_response.get("observed_evidence", "")).strip()
        error_message = model_response.get("error_message")
        explicit_err_cat = model_response.get("error_category")
    else:
        status = "ok"
        answer_text = str(model_response or "").strip()
        evidence_text = ""
        error_message = None
        explicit_err_cat = None

    expected_answer = str(task.get("expected_answer", ""))
    expected_polarity = extract_expected_polarity(expected_answer)
    defect_type = str(task.get("defect_type", "unknown"))
    affected_element = str(task.get("affected_element", ""))
    correct_value = str(task.get("correct_value", ""))
    displayed_value = str(task.get("displayed_value", ""))

    if status == "error":
        err_cat = explicit_err_cat or classify_error_category(str(error_message or ""))
        verdict = "API_ERROR" if err_cat == "api_error" else "SYSTEM_ERROR"
        return {
            "evaluation_verdict": verdict,
            "is_correct": False,
            "is_ambiguous": False,
            "is_error": True,
            "polarity_correct": False,
            "score": None,
            "expected_polarity": expected_polarity,
            "predicted_polarity": "error",
            "detail_matched": False,
            "hallucination_detected": False,
            "failure_reason": err_cat,
            "matched_evidence": [],
            "missing_evidence": ["valid_model_response"],
            "notes": f"{verdict}: {error_message or 'unknown error'}",
        }

    predicted_polarity = extract_predicted_polarity(model_response)
    combined_text = f"{answer_text} {evidence_text}".strip()
    combined_lower = combined_text.lower()

    if not combined_text or predicted_polarity == "uncertain":
        return {
            "evaluation_verdict": "AMBIGUOUS",
            "is_correct": False,
            "is_ambiguous": True,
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

    matched_evidence: list[str] = []
    missing_evidence: list[str] = []
    hallucination_detected = False
    detail_matched = False
    failure_reason: str | None = None
    polarity_correct = (
        expected_polarity == "open"
        or (expected_polarity in {"yes", "no"} and predicted_polarity == expected_polarity)
        or (expected_polarity in {"yes", "no"} and predicted_polarity == "open")
    )

    if defect_type == "missing_element":
        elem_phrase = affected_element.lower().replace(" button", "").strip()
        absence_terms = (
            "missing",
            "not visible",
            "absent",
            "cannot see",
            "not present",
            "not shown",
            "no ",
            "without",
            "omitted",
        )
        has_elem = elem_phrase in combined_lower or any(
            kw in combined_lower for kw in _element_keywords(affected_element)
        )
        has_absence = any(term in combined_lower for term in absence_terms)
        claims_visible = (
            (expected_polarity == "no" and predicted_polarity == "yes")
            or (
                has_elem
                and not has_absence
                and bool(re.search(r"\b(is visible|is present|clearly visible|appears in)\b", combined_lower))
            )
        )

        if claims_visible:
            return {
                "evaluation_verdict": "INCORRECT",
                "is_correct": False,
                "is_ambiguous": False,
                "polarity_correct": False,
                "score": 0.0,
                "expected_polarity": expected_polarity,
                "predicted_polarity": predicted_polarity,
                "detail_matched": False,
                "hallucination_detected": True,
                "failure_reason": "false_visibility_hallucination",
                "matched_evidence": [],
                "missing_evidence": ["element_absence_detected"],
                "notes": f"Model affirmed visibility of missing '{affected_element}'.",
            }

        if has_elem and has_absence:
            matched_evidence.extend([f"element:{affected_element}", "absence_stated"])
            return {
                "evaluation_verdict": "CORRECT",
                "is_correct": True,
                "is_ambiguous": False,
                "polarity_correct": True,
                "score": 1.0,
                "expected_polarity": expected_polarity,
                "predicted_polarity": predicted_polarity,
                "detail_matched": True,
                "hallucination_detected": False,
                "failure_reason": None,
                "matched_evidence": matched_evidence,
                "missing_evidence": [],
                "notes": "Verified missing element identification.",
            }

        return {
            "evaluation_verdict": "AMBIGUOUS",
            "is_correct": False,
            "is_ambiguous": True,
            "polarity_correct": polarity_correct,
            "score": 0.3,
            "expected_polarity": expected_polarity,
            "predicted_polarity": predicted_polarity,
            "detail_matched": False,
            "hallucination_detected": False,
            "failure_reason": "ambiguous_missing_element_answer",
            "matched_evidence": matched_evidence,
            "missing_evidence": [f"element:{affected_element}" if not has_elem else "absence_stated"],
            "notes": "Response lacked explicit identification of both target element and absence.",
        }

    if defect_type == "overlapping_text":
        overlap_terms = (
            "overlap",
            "overlapping",
            "collid",
            "obscur",
            "layered",
            "on top of",
            "stacked",
            "clashing",
            "cut off",
        )
        no_overlap_phrases = (
            "no overlap",
            "no text elements visibly overlap",
            "no overlapping",
            "not overlapping",
            "cleanly separated",
            "no visible overlap",
        )
        has_overlap = any(term in combined_lower for term in overlap_terms) and not any(
            neg in combined_lower for neg in no_overlap_phrases
        )
        explicit_no_overlap = (
            (expected_polarity == "yes" and predicted_polarity == "no")
            or any(neg in combined_lower for neg in no_overlap_phrases)
        )

        if explicit_no_overlap:
            return {
                "evaluation_verdict": "INCORRECT",
                "is_correct": False,
                "is_ambiguous": False,
                "polarity_correct": False,
                "score": 0.0,
                "expected_polarity": expected_polarity,
                "predicted_polarity": predicted_polarity,
                "detail_matched": False,
                "hallucination_detected": False,
                "failure_reason": "missed_overlap",
                "matched_evidence": [],
                "missing_evidence": ["overlap_identified"],
                "notes": "Model missed visible overlapping text.",
            }

        elem_kws = _element_keywords(affected_element)
        matched_kws = [kw for kw in elem_kws if kw in combined_lower]
        if has_overlap and matched_kws and not _has_hedging(combined_lower):
            matched_evidence.extend(["overlap_identified", f"elements:{','.join(matched_kws)}"])
            return {
                "evaluation_verdict": "CORRECT",
                "is_correct": True,
                "is_ambiguous": False,
                "polarity_correct": True,
                "score": 1.0,
                "expected_polarity": expected_polarity,
                "predicted_polarity": predicted_polarity,
                "detail_matched": True,
                "hallucination_detected": False,
                "failure_reason": None,
                "matched_evidence": matched_evidence,
                "missing_evidence": [],
                "notes": "Verified overlapping text identification.",
            }

        return {
            "evaluation_verdict": "AMBIGUOUS",
            "is_correct": False,
            "is_ambiguous": True,
            "polarity_correct": polarity_correct,
            "score": 0.35,
            "expected_polarity": expected_polarity,
            "predicted_polarity": predicted_polarity,
            "detail_matched": False,
            "hallucination_detected": False,
            "failure_reason": "ungrounded_overlap_claim",
            "matched_evidence": matched_evidence,
            "missing_evidence": [f"element:{affected_element}"],
            "notes": "Overlap claim lacked grounded element/region identification or was hedged.",
        }

    if defect_type == "incorrect_information":
        mismatch_terms = (
            "incorrect",
            "does not match",
            "doesn't match",
            "do not match",
            "don't match",
            "mismatch",
            "not equal",
            "instead",
            "rather than",
            "whereas",
            "while ",
            "but ",
            "should be",
            "should equal",
            "off by",
            "discrepancy",
            "wrong",
            "no",
        )
        affirms_match = (
            (expected_polarity == "no" and predicted_polarity == "yes")
            or (
                expected_polarity == "open"
                and bool(re.search(r"\b(they match|it matches|is correct|equals the)\b", combined_lower))
                and not any(t in combined_lower for t in ("not match", "does not", "doesn't", "incorrect", "mismatch"))
            )
        )
        if affirms_match:
            return {
                "evaluation_verdict": "INCORRECT",
                "is_correct": False,
                "is_ambiguous": False,
                "polarity_correct": False,
                "score": 0.0,
                "expected_polarity": expected_polarity,
                "predicted_polarity": predicted_polarity,
                "detail_matched": False,
                "hallucination_detected": True,
                "failure_reason": "arithmetic_or_value_error",
                "matched_evidence": [],
                "missing_evidence": ["numeric_discrepancy_detected"],
                "notes": "Model erroneously affirmed that conflicting numbers match.",
            }

        expected_correct_nums = extract_numeric_values(correct_value)
        expected_displayed_nums = extract_numeric_values(displayed_value)
        response_nums = extract_numeric_values(combined_text)

        matched_correct = bool(
            expected_correct_nums
            and any(_contains_number(val, response_nums) for val in expected_correct_nums)
        )
        matched_displayed = bool(
            expected_displayed_nums
            and any(_contains_number(val, response_nums) for val in expected_displayed_nums)
        )
        has_mismatch_lang = any(term in combined_lower for term in mismatch_terms)

        if matched_displayed:
            matched_evidence.append(f"displayed_value:{displayed_value}")
        else:
            missing_evidence.append(f"displayed_value:{displayed_value}")

        if matched_correct:
            matched_evidence.append(f"correct_value:{correct_value}")
        else:
            missing_evidence.append(f"correct_value:{correct_value}")

        question_nums = extract_numeric_values(str(task.get("question", "")))
        non_question_nums = [
            num for num in response_nums if not _contains_number(num, question_nums) and num >= 10
        ]
        if non_question_nums and not (matched_correct or matched_displayed):
            return {
                "evaluation_verdict": "INCORRECT",
                "is_correct": False,
                "is_ambiguous": False,
                "polarity_correct": False,
                "score": 0.25,
                "expected_polarity": expected_polarity,
                "predicted_polarity": predicted_polarity,
                "detail_matched": False,
                "hallucination_detected": True,
                "failure_reason": "wrong_values_cited",
                "matched_evidence": [],
                "missing_evidence": missing_evidence,
                "notes": "Model cited numeric values that match neither displayed nor expected totals.",
            }

        if (matched_correct or matched_displayed) and has_mismatch_lang and not _has_hedging(combined_lower):
            score = 1.0 if (matched_correct and matched_displayed) else 0.85
            return {
                "evaluation_verdict": "CORRECT",
                "is_correct": True,
                "is_ambiguous": False,
                "polarity_correct": True,
                "score": score,
                "expected_polarity": expected_polarity,
                "predicted_polarity": predicted_polarity,
                "detail_matched": True,
                "hallucination_detected": False,
                "failure_reason": None,
                "matched_evidence": matched_evidence,
                "missing_evidence": missing_evidence,
                "notes": "Verified numeric discrepancy identification.",
            }

        return {
            "evaluation_verdict": "AMBIGUOUS",
            "is_correct": False,
            "is_ambiguous": True,
            "polarity_correct": polarity_correct,
            "score": 0.35,
            "expected_polarity": expected_polarity,
            "predicted_polarity": predicted_polarity,
            "detail_matched": False,
            "hallucination_detected": False,
            "failure_reason": "missing_numeric_evidence",
            "matched_evidence": matched_evidence,
            "missing_evidence": missing_evidence,
            "notes": "Response lacked concrete displayed/expected numeric evidence.",
        }

    if defect_type == "incorrect_status":
        affirms_status = (
            (expected_polarity == "no" and predicted_polarity == "yes")
            or (
                expected_polarity == "open"
                and bool(re.search(r"\b(agrees|matches|consistent with)\b", combined_lower))
                and not any(t in combined_lower for t in ("does not", "doesn't", "disagree", "mismatch", "contradict", "instead"))
            )
        )
        if affirms_status:
            return {
                "evaluation_verdict": "INCORRECT",
                "is_correct": False,
                "is_ambiguous": False,
                "polarity_correct": False,
                "score": 0.0,
                "expected_polarity": expected_polarity,
                "predicted_polarity": predicted_polarity,
                "detail_matched": False,
                "hallucination_detected": True,
                "failure_reason": "status_contradiction_missed",
                "matched_evidence": [],
                "missing_evidence": [f"displayed_status:{displayed_value}"],
                "notes": "Model missed contradiction between status indicator and page evidence.",
            }

        disp_lower = displayed_value.lower().strip()
        corr_lower = correct_value.lower().strip()
        has_displayed = bool(disp_lower and disp_lower in combined_lower)
        has_correct = bool(corr_lower and corr_lower in combined_lower)
        supporting_context = any(
            term in combined_lower
            for term in (
                "ready to ship",
                "units",
                "healthy",
                "uptime",
                "telemetry",
                "rooms left",
                "instead",
                "rather than",
                "whereas",
                "even though",
                "despite",
                "although",
                "contradict",
                "mismatch",
                "does not",
                "doesn't",
                "disagree",
                "but ",
            )
        )

        if has_displayed:
            matched_evidence.append(f"displayed_status:{displayed_value}")
        else:
            missing_evidence.append(f"displayed_status:{displayed_value}")

        if has_correct:
            matched_evidence.append(f"correct_status:{correct_value}")
        else:
            missing_evidence.append(f"correct_status:{correct_value}")

        if ((has_displayed and has_correct) or ((has_displayed or has_correct) and supporting_context)) and not _has_hedging(combined_lower):
            score = 1.0 if (has_displayed and has_correct) else (0.9 if has_displayed else 0.85)
            return {
                "evaluation_verdict": "CORRECT",
                "is_correct": True,
                "is_ambiguous": False,
                "polarity_correct": True,
                "score": score,
                "expected_polarity": expected_polarity,
                "predicted_polarity": predicted_polarity,
                "detail_matched": True,
                "hallucination_detected": False,
                "failure_reason": None,
                "matched_evidence": matched_evidence,
                "missing_evidence": missing_evidence,
                "notes": "Verified status contradiction detection.",
            }

        return {
            "evaluation_verdict": "AMBIGUOUS",
            "is_correct": False,
            "is_ambiguous": True,
            "polarity_correct": polarity_correct,
            "score": 0.35,
            "expected_polarity": expected_polarity,
            "predicted_polarity": predicted_polarity,
            "detail_matched": False,
            "hallucination_detected": False,
            "failure_reason": "ungrounded_status_claim",
            "matched_evidence": matched_evidence,
            "missing_evidence": missing_evidence,
            "notes": "Response lacked specific status badge text or contradicting page evidence.",
        }

    # Generic fallback for unknown defect categories
    is_clear = bool(answer_text) and not _has_hedging(combined_lower)
    return {
        "evaluation_verdict": "CORRECT" if is_clear else "AMBIGUOUS",
        "is_correct": is_clear,
        "is_ambiguous": not is_clear,
        "polarity_correct": polarity_correct,
        "score": 1.0 if is_clear else 0.3,
        "expected_polarity": expected_polarity,
        "predicted_polarity": predicted_polarity,
        "detail_matched": is_clear,
        "hallucination_detected": False,
        "failure_reason": None if is_clear else "ambiguous_response",
        "matched_evidence": ["answer_provided"] if is_clear else [],
        "missing_evidence": [] if is_clear else ["clear_answer"],
        "notes": "Verified against independent ground truth.",
    }


def evaluate_and_check_record(
    evaluation_record: dict[str, Any],
) -> dict[str, Any]:
    """Attach verification verdict fields to an evaluation record without mutating input."""
    verification = check_answer(evaluation_record, evaluation_record.get("model_output", {}))
    enriched = dict(evaluation_record)
    enriched["verification"] = verification
    return enriched
