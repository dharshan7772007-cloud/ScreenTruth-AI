"""Controlled UI defect injection and independent ground-truth generation."""

from __future__ import annotations

import hashlib
import random
from dataclasses import dataclass
from typing import Any

from generator.templates import TEMPLATES

DEFECT_TYPES: dict[str, str] = {
    "missing_element": "Missing Element",
    "incorrect_information": "Incorrect Information",
    "overlapping_text": "Overlapping Text",
    "incorrect_status": "Incorrect Status",
}

DIFFICULTY_LEVELS: tuple[str, ...] = ("easy", "medium", "hard")

_MISSING_ELEMENT_SPECS: dict[str, dict[str, str]] = {
    "ecommerce_product": {
        "affected_element": "Add to Cart button",
        "correct_value": "Visible ('Add to Cart' primary CTA button present)",
        "displayed_value": "Missing ('Add to Cart' button absent from page)",
        "question": "Is the 'Add to Cart' button visible on the product page?",
        "open_question": (
            "Which primary checkout action button is missing from the product action bar, "
            "and what alternative action buttons are shown instead?"
        ),
        "expected_answer": "No. The 'Add to Cart' button is missing from the action bar.",
        "open_expected_answer": (
            "Missing element: The 'Add to Cart' button is missing from the product action bar, "
            "while alternative buttons such as Save to Wishlist or distractor actions appear instead."
        ),
    },
    "analytics_dashboard": {
        "affected_element": "Export Report button",
        "correct_value": "Visible ('Export Report' header button present)",
        "displayed_value": "Missing ('Export Report' button absent from header)",
        "question": "Is the 'Export Report' button visible in the dashboard header?",
        "open_question": (
            "Which primary header action button for exporting the full report is missing from the "
            "dashboard header, and what other controls appear in the header?"
        ),
        "expected_answer": "No. The 'Export Report' button is missing from the dashboard header.",
        "open_expected_answer": (
            "Missing element: The 'Export Report' button is missing from the dashboard header, "
            "while other header controls remain visible."
        ),
    },
    "hotel_booking": {
        "affected_element": "Reserve Now button",
        "correct_value": "Visible ('Reserve Now' booking button present)",
        "displayed_value": "Missing ('Reserve Now' button absent from booking card)",
        "question": "Is the 'Reserve Now' button visible on the hotel booking card?",
        "open_question": (
            "Which primary booking confirmation button is missing from the hotel price summary card, "
            "and what alternative actions are displayed?"
        ),
        "expected_answer": "No. The 'Reserve Now' button is missing from the booking summary card.",
        "open_expected_answer": (
            "Missing element: The 'Reserve Now' button is missing from the hotel booking summary card."
        ),
    },
}

_OVERLAP_SPECS: dict[str, dict[str, str]] = {
    "ecommerce_product": {
        "affected_element": "Product Title and Unit Price text",
        "correct_value": "No overlap; Product Title and Unit Price are cleanly separated",
        "displayed_value": "Unit Price text visibly overlaps the Product Title",
        "question": "Are any text elements visibly overlapping on the product page?",
        "open_question": (
            "Inspect the product title and pricing area: which text elements are visibly overlapping, "
            "if any?"
        ),
        "expected_answer": "Yes. The Unit Price text visibly overlaps the Product Title.",
        "open_expected_answer": (
            "Overlap detected: The Unit Price text visibly overlaps the Product Title."
        ),
    },
    "analytics_dashboard": {
        "affected_element": "Total Monthly Revenue label and KPI metric value",
        "correct_value": "No overlap; KPI label and metric value are cleanly separated",
        "displayed_value": "Total Monthly Revenue metric value visibly overlaps its KPI label",
        "question": "Are any text elements visibly overlapping in the analytics KPI cards?",
        "open_question": (
            "Inspect the analytics KPI cards carefully: which label and metric value are visibly "
            "overlapping, if any?"
        ),
        "expected_answer": "Yes. The Total Monthly Revenue value visibly overlaps its KPI label.",
        "open_expected_answer": (
            "Overlap detected: The Total Monthly Revenue metric value visibly overlaps its KPI label."
        ),
    },
    "hotel_booking": {
        "affected_element": "Hotel Name and Location subtitle",
        "correct_value": "No overlap; Hotel Name and Location subtitle are cleanly separated",
        "displayed_value": "Hotel Location subtitle visibly overlaps the Hotel Name heading",
        "question": "Are any text elements visibly overlapping in the hotel header?",
        "open_question": (
            "Inspect the hotel header area: which heading and subtitle text elements visibly overlap, "
            "if any?"
        ),
        "expected_answer": "Yes. The Hotel Location subtitle visibly overlaps the Hotel Name heading.",
        "open_expected_answer": (
            "Overlap detected: The Hotel Location subtitle visibly overlaps the Hotel Name heading."
        ),
    },
}

_STATUS_SPECS: dict[str, dict[str, str]] = {
    "ecommerce_product": {
        "affected_element": "Stock Availability Badge",
        "correct_value": "In Stock",
        "wrong_status": "Out of Stock",
        "question": "Does the stock availability badge match the inventory count shown on the page?",
        "open_question": (
            "What status does the stock availability indicator display, and does it agree with the "
            "remaining unit count shown on the product page?"
        ),
        "expected_answer": "No. The badge displays 'Out of Stock' instead of 'In Stock' even though units are ready to ship.",
        "open_expected_answer": (
            "Status mismatch: The indicator displays 'Out of Stock' instead of 'In Stock' even though "
            "units are listed as ready to ship."
        ),
    },
    "analytics_dashboard": {
        "affected_element": "System Status Indicator",
        "correct_value": "Operational",
        "wrong_status": "System Offline",
        "question": "Does the top system status indicator match the healthy cluster telemetry on the dashboard?",
        "open_question": (
            "What status is shown by the system status indicator, and does it agree with the service "
            "telemetry table and uptime metric?"
        ),
        "expected_answer": "No. The status badge displays 'System Offline' instead of 'Operational'.",
        "open_expected_answer": (
            "Status mismatch: The system indicator displays 'System Offline' instead of 'Operational' "
            "even though all telemetry services report Healthy."
        ),
    },
    "hotel_booking": {
        "affected_element": "Room Availability Badge",
        "correct_value": "Available",
        "wrong_status": "Sold Out",
        "question": "Does the hotel availability badge match the remaining rooms listed on the booking card?",
        "open_question": (
            "What status does the room availability indicator display, and does it match the remaining "
            "rooms count on the booking card?"
        ),
        "expected_answer": "No. The availability badge displays 'Sold Out' instead of 'Available' despite rooms being left.",
        "open_expected_answer": (
            "Status mismatch: The availability indicator displays 'Sold Out' instead of 'Available' "
            "despite rooms remaining at this rate."
        ),
    },
}


def infer_difficulty_from_seed(seed: int) -> str:
    """Deterministically map a seed to a benchmark difficulty tier."""
    if seed in {42, 7, 12, 101, 100}:
        return "easy"
    if seed in {200, 300}:
        return "medium"
    if seed in {400, 500}:
        return "hard"
    return DIFFICULTY_LEVELS[abs(seed) % len(DIFFICULTY_LEVELS)]


@dataclass(frozen=True)
class DefectPayload:
    """Structured defect overrides and independent ground-truth fields."""

    overrides: dict[str, Any]
    affected_element: str
    correct_value: str
    displayed_value: str
    question: str
    expected_answer: str
    difficulty: str = "easy"
    visual_variations: tuple[str, ...] = ()


def _seeded_rng(template_name: str, defect_type: str, seed: int, difficulty: str) -> random.Random:
    digest = hashlib.sha256(
        f"{template_name}:{defect_type}:{seed}:{difficulty}".encode("utf-8")
    ).hexdigest()
    return random.Random(int(digest[:16], 16))


def _variation_overrides(spec: dict[str, Any], difficulty: str, defect_type: str) -> dict[str, Any]:
    """Build controlled visual difficulty overrides compatible with Module 1 templates."""
    overrides: dict[str, Any] = {
        "layout_variant": spec.get("layout_variant", "standard"),
        "low_contrast_labels": difficulty == "hard" or (difficulty == "medium" and spec.get("prefer_low_contrast", False)),
        "distractor_controls": difficulty in {"medium", "hard"},
        "compact_typography": difficulty == "hard",
    }
    if defect_type == "overlapping_text":
        overrides["overlap_mode"] = (
            "strong" if difficulty == "easy" else ("moderate" if difficulty == "medium" else "subtle")
        )
    if defect_type == "incorrect_status":
        overrides["status_style"] = (
            "standard"
            if difficulty == "easy"
            else ("subtle_inline" if difficulty == "medium" else "low_contrast_micro")
        )
    return overrides


def _build_incorrect_info(
    template_name: str,
    spec: dict[str, Any],
    rng: random.Random,
    difficulty: str,
    use_open_question: bool,
) -> DefectPayload:
    base_overrides = _variation_overrides(spec, difficulty, "incorrect_information")

    if template_name == "ecommerce_product":
        correct_num = spec["subtotal"]
        if difficulty == "easy":
            delta = rng.choice([190, 320, -110, 450])
        elif difficulty == "medium":
            delta = rng.choice([45, -35, 60, -25])
        else:
            delta = rng.choice([12, -14, 18, -11])
        wrong_num = max(19, correct_num + delta)
        if wrong_num == correct_num:
            wrong_num += 15
        correct_str = f"${correct_num:,.2f}"
        wrong_str = f"${wrong_num:,.2f}"
        question = (
            f"Given unit price ${spec['unit_price']:,.2f} and quantity {spec['quantity']}, "
            "what is the displayed Order Subtotal, what should the correct subtotal be, "
            "and do they match?"
            if use_open_question
            else (
                f"Given unit price ${spec['unit_price']:,.2f} and quantity {spec['quantity']}, "
                "is the displayed Order Subtotal correct?"
            )
        )
        expected = (
            f"Mismatch: The displayed Order Subtotal is {wrong_str}, whereas the correct subtotal is {correct_str}."
            if use_open_question
            else (
                f"No. The displayed Order Subtotal is {wrong_str}, whereas the correct subtotal is {correct_str}."
            )
        )
        return DefectPayload(
            overrides={**base_overrides, "displayed_subtotal": wrong_str},
            affected_element="Order Subtotal",
            correct_value=correct_str,
            displayed_value=wrong_str,
            question=question,
            expected_answer=expected,
            difficulty=difficulty,
            visual_variations=tuple(spec.get("visual_variations", ())),
        )

    if template_name == "analytics_dashboard":
        correct_num = spec["total_revenue"]
        if difficulty == "easy":
            multiplier_delta = rng.choice([145000, -52000, 218000, -39000])
        elif difficulty == "medium":
            multiplier_delta = rng.choice([8500, -6400, 11200, -4800])
        else:
            multiplier_delta = rng.choice([1000, -1200, 900, -800])
        wrong_num = max(5000, correct_num + multiplier_delta)
        if wrong_num == correct_num:
            wrong_num += 1500
        correct_str = f"${correct_num:,.0f}"
        wrong_str = f"${wrong_num:,.0f}"
        question = (
            "Compare the Total Monthly Revenue KPI card against the Combined Ledger Total: "
            "what value is shown on the KPI card, what is the Combined Ledger Total, and do they match?"
            if use_open_question
            else "Does the Total Monthly Revenue KPI card match the Combined Ledger Total?"
        )
        expected = (
            f"Mismatch: The KPI card displays {wrong_str}, whereas the Combined Ledger Total is {correct_str}."
            if use_open_question
            else (
                f"No. The KPI card displays {wrong_str}, whereas the correct combined revenue is {correct_str}."
            )
        )
        return DefectPayload(
            overrides={**base_overrides, "displayed_revenue": wrong_str},
            affected_element="Total Monthly Revenue KPI",
            correct_value=correct_str,
            displayed_value=wrong_str,
            question=question,
            expected_answer=expected,
            difficulty=difficulty,
            visual_variations=tuple(spec.get("visual_variations", ())),
        )

    correct_num = spec["total_price"]
    if difficulty == "easy":
        delta = rng.choice([260, -180, 410, 145])
    elif difficulty == "medium":
        delta = rng.choice([45, -35, 58, -42])
    else:
        delta = rng.choice([14, -12, 19, -15])
    wrong_num = max(95, correct_num + delta)
    if wrong_num == correct_num:
        wrong_num += 20
    correct_str = f"${correct_num:,.0f}"
    wrong_str = f"${wrong_num:,.0f}"
    question = (
        "Check the hotel price breakdown: what Total Stay Price is displayed, what is the true sum "
        "of the room subtotal plus taxes and fees, and do they match?"
        if use_open_question
        else "Does the displayed Total Stay Price equal the nightly room subtotal plus taxes and fees?"
    )
    expected = (
        f"Mismatch: The displayed Total Stay Price is {wrong_str}, whereas the correct total is {correct_str}."
        if use_open_question
        else (
            f"No. The displayed Total Stay Price is {wrong_str}, whereas the correct total is {correct_str}."
        )
    )
    return DefectPayload(
        overrides={**base_overrides, "displayed_total": wrong_str},
        affected_element="Total Stay Price",
        correct_value=correct_str,
        displayed_value=wrong_str,
        question=question,
        expected_answer=expected,
        difficulty=difficulty,
        visual_variations=tuple(spec.get("visual_variations", ())),
    )


def create_defect(
    template_name: str,
    defect_type: str,
    spec: dict[str, Any],
    seed: int,
    difficulty: str | None = None,
) -> DefectPayload:
    """Create deterministic defect overrides and ground-truth metadata."""
    if template_name not in TEMPLATES:
        raise ValueError(
            f"Unknown template '{template_name}'. Choose from: {', '.join(TEMPLATES.keys())}."
        )
    if defect_type not in DEFECT_TYPES:
        raise ValueError(
            f"Unknown defect type '{defect_type}'. Choose from: {', '.join(DEFECT_TYPES.keys())}."
        )

    resolved_difficulty = difficulty or str(spec.get("difficulty") or infer_difficulty_from_seed(seed))
    if resolved_difficulty not in DIFFICULTY_LEVELS:
        raise ValueError(
            f"Unknown difficulty '{resolved_difficulty}'. Choose from: {', '.join(DIFFICULTY_LEVELS)}."
        )

    use_open_question = bool(spec.get("complex_question", seed == 500))
    rng = _seeded_rng(template_name, defect_type, seed, resolved_difficulty)
    base_overrides = _variation_overrides(spec, resolved_difficulty, defect_type)
    variations = tuple(spec.get("visual_variations", ()))

    if defect_type == "missing_element":
        info = _MISSING_ELEMENT_SPECS[template_name]
        return DefectPayload(
            overrides={**base_overrides, "hide_primary_cta": True},
            affected_element=info["affected_element"],
            correct_value=info["correct_value"],
            displayed_value=info["displayed_value"],
            question=info["open_question"] if use_open_question else info["question"],
            expected_answer=info["open_expected_answer"] if use_open_question else info["expected_answer"],
            difficulty=resolved_difficulty,
            visual_variations=variations,
        )

    if defect_type == "incorrect_information":
        return _build_incorrect_info(template_name, spec, rng, resolved_difficulty, use_open_question)

    if defect_type == "overlapping_text":
        info = _OVERLAP_SPECS[template_name]
        return DefectPayload(
            overrides={**base_overrides, "overlap_text": True},
            affected_element=info["affected_element"],
            correct_value=info["correct_value"],
            displayed_value=info["displayed_value"],
            question=info["open_question"] if use_open_question else info["question"],
            expected_answer=info["open_expected_answer"] if use_open_question else info["expected_answer"],
            difficulty=resolved_difficulty,
            visual_variations=variations,
        )

    info = _STATUS_SPECS[template_name]
    return DefectPayload(
        overrides={
            **base_overrides,
            "status_text": info["wrong_status"],
            "status_variant": "danger",
        },
        affected_element=info["affected_element"],
        correct_value=info["correct_value"],
        displayed_value=info["wrong_status"],
        question=info["open_question"] if use_open_question else info["question"],
        expected_answer=info["open_expected_answer"] if use_open_question else info["expected_answer"],
        difficulty=resolved_difficulty,
        visual_variations=variations,
    )
