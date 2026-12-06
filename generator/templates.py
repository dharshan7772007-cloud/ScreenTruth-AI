"""Realistic HTML/CSS website templates for synthetic screenshot generation."""

from __future__ import annotations

import html
import random
from typing import Any

TEMPLATES: dict[str, str] = {
    "ecommerce_product": "E-commerce Product Page",
    "analytics_dashboard": "Analytics Dashboard",
    "hotel_booking": "Hotel Booking Page",
}

_ECOMMERCE_VARIANTS: list[dict[str, Any]] = [
    {
        "product_kind": "headphones",
        "store_name": "VoltCraft Store",
        "breadcrumb": "Electronics / Audio / Wireless Headphones",
        "sku": "VC-ANC-900",
        "brand": "VoltCraft Audio",
        "title": "AeroStudio Pro Wireless ANC Headphones",
        "subtitle": "40mm custom planar drivers, 48-hour battery life, adaptive spatial audio",
        "rating": "4.8",
        "reviews_count": "1,428",
        "unit_price": 149,
        "original_price": 219,
        "quantity": 2,
        "stock_count": 18,
        "color_selected": "Obsidian Slate",
        "colors": [("Obsidian Slate", "#1e293b"), ("Silver Mist", "#cbd5e1"), ("Deep Cobalt", "#1d4ed8")],
        "accent": "#2563eb",
        "accent_dark": "#1d4ed8",
        "reviewer": "Marcus Chen",
        "review_quote": "Crystal-clear calls on flights and zero ear fatigue after 6-hour coding sessions.",
        "specs": [
            ("Connectivity", "Bluetooth 5.4 & USB-C Lossless"),
            ("Noise Cancellation", "Hybrid -45dB Adaptive ANC"),
            ("Shipping", "Free Express 2-Day Delivery"),
        ],
    },
    {
        "product_kind": "keyboard",
        "store_name": "KeyForge Labs",
        "breadcrumb": "Accessories / Peripherals / Mechanical Keyboards",
        "sku": "KF-75-AL",
        "brand": "KeyForge Hardware",
        "title": "Tactile75 CNC Aluminum Mechanical Keyboard",
        "subtitle": "Gasket-mounted 75% layout, hot-swappable switches, tri-mode wireless",
        "rating": "4.9",
        "reviews_count": "892",
        "unit_price": 175,
        "original_price": 225,
        "quantity": 2,
        "stock_count": 14,
        "color_selected": "Graphite Anodized",
        "colors": [("Graphite Anodized", "#334155"), ("Warm Sand", "#d6d3d1"), ("Forest Pine", "#14532d")],
        "accent": "#0f766e",
        "accent_dark": "#115e59",
        "reviewer": "Elena Rostova",
        "review_quote": "Solid machined aluminum chassis with zero ping. Best typing feel in my studio.",
        "specs": [
            ("Frame Material", "6063 CNC Bead-Blasted Aluminum"),
            ("Battery", "4,000 mAh (Up to 180 hrs)"),
            ("Shipping", "Free Next-Day Courier"),
        ],
    },
    {
        "product_kind": "monitor",
        "store_name": "LuminaGear",
        "breadcrumb": "Workspace / Displays / Studio Monitors",
        "sku": "LG-27-4K",
        "brand": "Lumina Display",
        "title": "ClarityView 27\" 4K IPS Reference Monitor",
        "subtitle": "99% DCI-P3 factory calibrated, 90W USB-C power delivery, ergonomic stand",
        "rating": "4.7",
        "reviews_count": "634",
        "unit_price": 320,
        "original_price": 410,
        "quantity": 2,
        "stock_count": 9,
        "color_selected": "Matte Charcoal",
        "colors": [("Matte Charcoal", "#0f172a"), ("Platinum Gray", "#94a3b8")],
        "accent": "#4f46e5",
        "accent_dark": "#4338ca",
        "reviewer": "Devon Patel",
        "review_quote": "Single USB-C cable charges my laptop and drives crisp 4K text all day.",
        "specs": [
            ("Panel", "27-inch 3840x2160 IPS Anti-Glare"),
            ("Color Accuracy", "Delta E < 1.5 Factory Calibrated"),
            ("Shipping", "Insured 2-Day Express Included"),
        ],
    },
]

_ANALYTICS_VARIANTS: list[dict[str, Any]] = [
    {
        "product_name": "CloudPulse Analytics",
        "workspace": "North America Production",
        "user_name": "Sarah Jenkins",
        "user_role": "VP of Operations",
        "date_range": "Nov 1 - Nov 30, 2026",
        "sub_revenue": 84200,
        "ent_revenue": 44200,
        "active_users": "48,920",
        "active_users_delta": "+12.4%",
        "conversion_rate": "4.82%",
        "conversion_delta": "+0.6%",
        "uptime_pct": "99.98%",
        "services": [
            ("Subscription Billing", "$84,200", "99.99%", "Healthy"),
            ("Enterprise API Tier", "$44,200", "99.97%", "Healthy"),
            ("Event Ingestion Pipeline", "14.2M / day", "99.98%", "Healthy"),
            ("Webhook Delivery Workers", "99.4% < 120ms", "99.96%", "Healthy"),
        ],
    },
    {
        "product_name": "FinLedger Telemetry",
        "workspace": "Global Payments Cluster",
        "user_name": "Arjun Mehta",
        "user_role": "Head of Platform",
        "date_range": "Oct 1 - Oct 31, 2026",
        "sub_revenue": 112500,
        "ent_revenue": 63500,
        "active_users": "71,340",
        "active_users_delta": "+9.8%",
        "conversion_rate": "5.14%",
        "conversion_delta": "+0.4%",
        "uptime_pct": "99.99%",
        "services": [
            ("Merchant Subscriptions", "$112,500", "99.99%", "Healthy"),
            ("Enterprise Settlement", "$63,500", "99.98%", "Healthy"),
            ("Fraud Scoring Engine", "3.8M checks", "100.0%", "Healthy"),
            ("Ledger Sync Cluster", "18ms p95", "99.99%", "Healthy"),
        ],
    },
    {
        "product_name": "StreamOps Console",
        "workspace": "EU-West Edge Network",
        "user_name": "Clara Lindqvist",
        "user_role": "Director of Engineering",
        "date_range": "Sep 1 - Sep 30, 2026",
        "sub_revenue": 68400,
        "ent_revenue": 29600,
        "active_users": "35,610",
        "active_users_delta": "+15.1%",
        "conversion_rate": "3.95%",
        "conversion_delta": "+0.5%",
        "uptime_pct": "99.95%",
        "services": [
            ("Pro Plan Recurring", "$68,400", "99.96%", "Healthy"),
            ("Enterprise Data Streams", "$29,600", "99.95%", "Healthy"),
            ("Edge Cache Nodes", "42 Regions", "99.99%", "Healthy"),
            ("Alert Routing Engine", "0 Dropped", "99.94%", "Healthy"),
        ],
    },
]

_HOTEL_VARIANTS: list[dict[str, Any]] = [
    {
        "brand_name": "StaySphere",
        "hotel_name": "The Meridian Riverside Hotel",
        "location": "Back Bay, Boston • 0.3 mi from Public Garden",
        "checkin": "Fri, Nov 13",
        "checkout": "Mon, Nov 16",
        "nights": 3,
        "guests": "2 Adults",
        "rating_score": "9.3",
        "rating_label": "Superb",
        "reviews_count": "1,248",
        "room_type": "Deluxe King River View Suite",
        "room_details": "420 sq ft • King Bed • Free High-Speed Wi-Fi • Breakfast Included",
        "rooms_left": 4,
        "nightly_rate": 220,
        "taxes_fees": 66,
        "cancellation": "Free cancellation until Nov 11",
        "amenities": ["Free Wi-Fi", "Rooftop Lounge", "24/7 Fitness Center", "Airport Shuttle", "Spa & Sauna"],
    },
    {
        "brand_name": "StaySphere",
        "hotel_name": "Aurelia Harbor Boutique Hotel",
        "location": "Waterfront District, Seattle • Steps from Pike Place",
        "checkin": "Thu, Dec 3",
        "checkout": "Sun, Dec 6",
        "nights": 3,
        "guests": "2 Adults",
        "rating_score": "9.1",
        "rating_label": "Wonderful",
        "reviews_count": "964",
        "room_type": "Corner Harbor Terrace Room",
        "room_details": "385 sq ft • Queen Bed • Private Balcony • Espresso Bar",
        "rooms_left": 3,
        "nightly_rate": 195,
        "taxes_fees": 58,
        "cancellation": "Free cancellation until Dec 1",
        "amenities": ["Harbor View", "Free Wi-Fi", "Artisan Breakfast", "EV Charging", "Concierge"],
    },
    {
        "brand_name": "StaySphere",
        "hotel_name": "Kestrel Grand Austin",
        "location": "Downtown 2nd Street District, Austin • Walk Score 96",
        "checkin": "Fri, Oct 23",
        "checkout": "Mon, Oct 26",
        "nights": 3,
        "guests": "2 Adults",
        "rating_score": "9.4",
        "rating_label": "Exceptional",
        "reviews_count": "1,610",
        "room_type": "Executive Skyline Suite",
        "room_details": "460 sq ft • King Bed • City Skyline View • Late Checkout",
        "rooms_left": 5,
        "nightly_rate": 240,
        "taxes_fees": 72,
        "cancellation": "Free cancellation until Oct 21",
        "amenities": ["Heated Pool", "Free Wi-Fi", "Valet Parking", "Skyline Terrace", "Co-working Lounge"],
    },
]


_EXTRA_ECOMMERCE_VARIANTS: list[dict[str, Any]] = [
    {
        "product_kind": "headphones",
        "store_name": "AcoustiCore Direct",
        "breadcrumb": "Audio / Studio / Reference IEM & Over-Ear",
        "sku": "AC-PRO-440",
        "brand": "AcoustiCore Pro",
        "title": "PulseMaster Studio Open-Back Reference Headphones",
        "subtitle": "50mm beryllium transducers, balanced XLR + 6.3mm cable, velour pads",
        "rating": "4.8",
        "reviews_count": "715",
        "unit_price": 189.50,
        "original_price": 249.00,
        "quantity": 3,
        "stock_count": 11,
        "color_selected": "Titanium Gray",
        "colors": [("Titanium Gray", "#475569"), ("Brushed Silver", "#cbd5e1"), ("Carbon Black", "#0f172a")],
        "accent": "#2563eb",
        "accent_dark": "#1d4ed8",
        "reviewer": "Hannah Brooks",
        "review_quote": "Neutral midrange response for mastering sessions with featherweight clamp force.",
        "specs": [
            ("Impedance", "120 Ohms Studio Grade"),
            ("Driver", "50mm Dynamic Beryllium"),
            ("Shipping", "Free 2-Day Insured Courier"),
        ],
    },
    {
        "product_kind": "monitor",
        "store_name": "PixelCraft Hardware",
        "breadcrumb": "Displays / Creator / UltraSharp Series",
        "sku": "PC-32U-OLED",
        "brand": "PixelCraft Studio",
        "title": "LumaPro 32\" 4K OLED Colorist Display",
        "subtitle": "Hardware LUT calibration, 99.5% AdobeRGB, Thunderbolt 4 hub",
        "rating": "4.9",
        "reviews_count": "518",
        "unit_price": 425.00,
        "original_price": 510.00,
        "quantity": 3,
        "stock_count": 6,
        "color_selected": "Anodized Slate",
        "colors": [("Anodized Slate", "#1e293b"), ("Alloy Silver", "#94a3b8")],
        "accent": "#0f766e",
        "accent_dark": "#115e59",
        "reviewer": "Lucas Meyer",
        "review_quote": "True blacks and uniform white point across the entire 32-inch panel.",
        "specs": [
            ("Resolution", "3840x2160 120Hz OLED"),
            ("Calibration", "Delta E < 1.0 Verified Report"),
            ("Shipping", "White-Glove 2-Day Delivery"),
        ],
    },
]

_EXTRA_ANALYTICS_VARIANTS: list[dict[str, Any]] = [
    {
        "product_name": "MetricGrid Cloud",
        "workspace": "APAC Real-Time Cluster",
        "user_name": "Priya Nair",
        "user_role": "VP of Data Engineering",
        "date_range": "Aug 1 - Aug 31, 2026",
        "sub_revenue": 84350,
        "ent_revenue": 44450,
        "active_users": "62,180",
        "active_users_delta": "+8.7%",
        "conversion_rate": "4.41%",
        "conversion_delta": "+0.3%",
        "uptime_pct": "99.97%",
        "services": [
            ("Recurring Subscriptions", "$84,350", "99.98%", "Healthy"),
            ("Enterprise Contracts", "$44,450", "99.96%", "Healthy"),
            ("Stream Collectors", "19.4M / day", "99.97%", "Healthy"),
            ("Query Engine Nodes", "24ms p95", "99.99%", "Healthy"),
        ],
    },
    {
        "product_name": "VantageOps BI",
        "workspace": "US-East Production Mesh",
        "user_name": "Daniel Kim",
        "user_role": "Principal SRE",
        "date_range": "Jul 1 - Jul 31, 2026",
        "sub_revenue": 93750,
        "ent_revenue": 38650,
        "active_users": "54,890",
        "active_users_delta": "+11.2%",
        "conversion_rate": "4.68%",
        "conversion_delta": "+0.5%",
        "uptime_pct": "99.99%",
        "services": [
            ("Workspace Plans", "$93,750", "99.99%", "Healthy"),
            ("Dedicated VPC Tier", "$38,650", "99.98%", "Healthy"),
            ("Metrics Aggregator", "11.6M / day", "99.99%", "Healthy"),
            ("Alert Dispatcher", "0 Backlog", "100.0%", "Healthy"),
        ],
    },
]

_EXTRA_HOTEL_VARIANTS: list[dict[str, Any]] = [
    {
        "brand_name": "StaySphere",
        "hotel_name": "The Halcyon Cathedral Square Hotel",
        "location": "Old Town Historic Quarter, Savannah • 0.2 mi to Riverwalk",
        "checkin": "Thu, Nov 19",
        "checkout": "Mon, Nov 23",
        "nights": 4,
        "guests": "2 Adults",
        "rating_score": "9.2",
        "rating_label": "Superb",
        "reviews_count": "1,092",
        "room_type": "Veranda Courtyard King Suite",
        "room_details": "445 sq ft • King Bed • Courtyard Balcony • Artisan Breakfast",
        "rooms_left": 3,
        "nightly_rate": 189,
        "taxes_fees": 74,
        "cancellation": "Free cancellation until Nov 17",
        "amenities": ["Free Wi-Fi", "Courtyard Pool", "Bistro Dining", "Valet Parking", "24h Concierge"],
    },
    {
        "brand_name": "StaySphere",
        "hotel_name": "Solstice Ridge Alpine Lodge",
        "location": "Upper Village Promenade, Aspen • Ski-In Trail Access",
        "checkin": "Fri, Dec 11",
        "checkout": "Tue, Dec 15",
        "nights": 4,
        "guests": "2 Adults",
        "rating_score": "9.5",
        "rating_label": "Exceptional",
        "reviews_count": "842",
        "room_type": "Panorama Timber Loft Suite",
        "room_details": "510 sq ft • King Bed • Fireplace • Heated Boot Locker",
        "rooms_left": 2,
        "nightly_rate": 265,
        "taxes_fees": 88,
        "cancellation": "Free cancellation until Dec 9",
        "amenities": ["Spa & Thermal Pool", "Free Wi-Fi", "Ski Concierge", "Airport Transfer", "Lounge"],
    },
]


def _resolve_difficulty(seed: int, difficulty: str | None) -> str:
    if difficulty is not None:
        return difficulty
    if seed in {42, 7, 12, 101, 100}:
        return "easy"
    if seed in {200, 300}:
        return "medium"
    if seed in {400, 500}:
        return "hard"
    return ("easy", "medium", "hard")[abs(seed) % 3]


def build_template_spec(
    template_name: str,
    seed: int,
    difficulty: str | None = None,
) -> dict[str, Any]:
    """Build deterministic baseline content and visual variation metadata from seed."""
    if template_name not in TEMPLATES:
        raise ValueError(
            f"Unknown template '{template_name}'. Choose from: {', '.join(TEMPLATES.keys())}."
        )

    resolved_diff = _resolve_difficulty(seed, difficulty)
    rng = random.Random(seed)

    if template_name == "ecommerce_product":
        pool = (
            _ECOMMERCE_VARIANTS
            if resolved_diff == "easy" and seed in {42, 7, 12, 101}
            else _ECOMMERCE_VARIANTS + _EXTRA_ECOMMERCE_VARIANTS
        )
        base = dict(rng.choice(pool))
        base["subtotal"] = round(base["unit_price"] * base["quantity"], 2)
        base["status_text"] = "In Stock"
        layout_options = ["standard"] if resolved_diff == "easy" else (
            ["reversed", "compact_stacked"] if resolved_diff == "medium" else ["reversed", "compact_stacked", "dense_repositioned"]
        )
    elif template_name == "analytics_dashboard":
        pool = (
            _ANALYTICS_VARIANTS
            if resolved_diff == "easy" and seed in {42, 7, 12, 101}
            else _ANALYTICS_VARIANTS + _EXTRA_ANALYTICS_VARIANTS
        )
        base = dict(rng.choice(pool))
        base["total_revenue"] = base["sub_revenue"] + base["ent_revenue"]
        base["status_text"] = "Operational"
        layout_options = ["standard"] if resolved_diff == "easy" else (
            ["sidebar_right", "top_nav_compact"] if resolved_diff == "medium" else ["sidebar_right", "top_nav_compact", "reordered_kpis"]
        )
        kpi_order = [0, 1, 2, 3]
        if resolved_diff in {"medium", "hard"}:
            rng.shuffle(kpi_order)
        base["kpi_order"] = kpi_order
    else:
        pool = (
            _HOTEL_VARIANTS
            if resolved_diff == "easy" and seed in {42, 7, 12, 101}
            else _HOTEL_VARIANTS + _EXTRA_HOTEL_VARIANTS
        )
        base = dict(rng.choice(pool))
        base["total_price"] = base["nightly_rate"] * base["nights"] + base["taxes_fees"]
        base["status_text"] = "Available"
        layout_options = ["standard"] if resolved_diff == "easy" else (
            ["price_left", "compact_header"] if resolved_diff == "medium" else ["price_left", "compact_header", "dense_summary"]
        )

    layout_variant = rng.choice(layout_options)
    prefer_low_contrast = resolved_diff == "hard" or (resolved_diff == "medium" and seed in {300})
    complex_question = seed == 500

    variations: list[str] = []
    if layout_variant != "standard":
        variations.append(f"layout:{layout_variant}")
    if resolved_diff in {"medium", "hard"}:
        variations.append("similar_distractor_elements")
    if prefer_low_contrast:
        variations.append("small_low_contrast_labels")
    if resolved_diff == "hard":
        variations.append("subtle_defect_magnitude")
    if complex_question:
        variations.append("complex_multi_part_question")

    base["difficulty"] = resolved_diff
    base["layout_variant"] = layout_variant
    base["prefer_low_contrast"] = prefer_low_contrast
    base["complex_question"] = complex_question
    base["visual_variations"] = variations
    return base


def _esc(value: Any) -> str:
    return html.escape(str(value), quote=True)


def _render_product_svg(spec: dict[str, Any]) -> str:
    kind = spec.get("product_kind", "monitor")
    accent = spec["accent"]

    if kind == "headphones":
        return f"""<svg width="320" height="260" viewBox="0 0 320 260" fill="none" xmlns="http://www.w3.org/2000/svg">
          <ellipse cx="160" cy="228" rx="88" ry="12" fill="#CBD5E1" opacity="0.6"/>
          <path d="M84 142 C84 78, 236 78, 236 142" stroke="#0F172A" stroke-width="18" stroke-linecap="round"/>
          <path d="M92 138 C92 86, 228 86, 228 138" stroke="#334155" stroke-width="8" stroke-linecap="round"/>
          <rect x="64" y="132" width="34" height="72" rx="16" fill="#0F172A"/>
          <rect x="74" y="142" width="22" height="52" rx="10" fill="{accent}"/>
          <rect x="222" y="132" width="34" height="72" rx="16" fill="#0F172A"/>
          <rect x="224" y="142" width="22" height="52" rx="10" fill="{accent}"/>
          <circle cx="81" cy="168" r="7" fill="#FFFFFF" opacity="0.85"/>
          <circle cx="239" cy="168" r="7" fill="#FFFFFF" opacity="0.85"/>
        </svg>"""

    if kind == "keyboard":
        return f"""<svg width="330" height="250" viewBox="0 0 330 250" fill="none" xmlns="http://www.w3.org/2000/svg">
          <ellipse cx="165" cy="202" rx="125" ry="14" fill="#CBD5E1" opacity="0.65"/>
          <rect x="30" y="74" width="270" height="114" rx="14" fill="#1E293B"/>
          <rect x="38" y="82" width="254" height="98" rx="9" fill="#0F172A"/>
          <rect x="48" y="92" width="24" height="18" rx="4" fill="{accent}"/>
          <rect x="76" y="92" width="18" height="18" rx="4" fill="#334155"/>
          <rect x="98" y="92" width="18" height="18" rx="4" fill="#334155"/>
          <rect x="120" y="92" width="18" height="18" rx="4" fill="#334155"/>
          <rect x="142" y="92" width="18" height="18" rx="4" fill="#334155"/>
          <rect x="164" y="92" width="18" height="18" rx="4" fill="#334155"/>
          <rect x="186" y="92" width="18" height="18" rx="4" fill="#334155"/>
          <rect x="208" y="92" width="18" height="18" rx="4" fill="#334155"/>
          <rect x="230" y="92" width="18" height="18" rx="4" fill="#334155"/>
          <rect x="252" y="92" width="30" height="18" rx="4" fill="{accent}"/>
          <rect x="48" y="116" width="30" height="18" rx="4" fill="#334155"/>
          <rect x="82" y="116" width="18" height="18" rx="4" fill="#475569"/>
          <rect x="104" y="116" width="18" height="18" rx="4" fill="#475569"/>
          <rect x="126" y="116" width="18" height="18" rx="4" fill="#475569"/>
          <rect x="148" y="116" width="18" height="18" rx="4" fill="#475569"/>
          <rect x="170" y="116" width="18" height="18" rx="4" fill="#475569"/>
          <rect x="192" y="116" width="18" height="18" rx="4" fill="#475569"/>
          <rect x="214" y="116" width="18" height="18" rx="4" fill="#475569"/>
          <rect x="236" y="116" width="46" height="18" rx="4" fill="#334155"/>
          <rect x="48" y="142" width="38" height="18" rx="4" fill="#334155"/>
          <rect x="90" y="142" width="126" height="18" rx="4" fill="#E2E8F0"/>
          <rect x="220" y="142" width="28" height="18" rx="4" fill="#334155"/>
          <rect x="252" y="142" width="30" height="18" rx="4" fill="{accent}"/>
        </svg>"""

    return f"""<svg width="320" height="250" viewBox="0 0 320 250" fill="none" xmlns="http://www.w3.org/2000/svg">
      <ellipse cx="160" cy="222" rx="95" ry="12" fill="#CBD5E1" opacity="0.65"/>
      <rect x="42" y="42" width="236" height="146" rx="12" fill="#0F172A"/>
      <rect x="50" y="50" width="220" height="126" rx="6" fill="#1E293B"/>
      <rect x="64" y="64" width="110" height="96" rx="6" fill="{accent}" opacity="0.28"/>
      <rect x="74" y="76" width="90" height="14" rx="4" fill="#FFFFFF" opacity="0.85"/>
      <rect x="74" y="98" width="66" height="10" rx="3" fill="#CBD5E1" opacity="0.7"/>
      <rect x="184" y="64" width="72" height="44" rx="6" fill="{accent}" opacity="0.8"/>
      <rect x="184" y="116" width="72" height="44" rx="6" fill="#334155"/>
      <rect x="146" y="188" width="28" height="22" rx="3" fill="#334155"/>
      <rect x="112" y="208" width="96" height="8" rx="4" fill="#475569"/>
    </svg>"""


def _render_ecommerce_html(spec: dict[str, Any], overrides: dict[str, Any]) -> str:
    hide_cta = bool(overrides.get("hide_primary_cta", False))
    displayed_subtotal = overrides.get("displayed_subtotal", f"${spec['subtotal']:,.2f}")
    status_text = overrides.get("status_text", spec["status_text"])
    status_variant = overrides.get("status_variant", "ok")
    overlap_enabled = bool(overrides.get("overlap_text", False))
    overlap_mode = overrides.get("overlap_mode", "strong")
    layout_variant = overrides.get("layout_variant", spec.get("layout_variant", "standard"))
    low_contrast = bool(overrides.get("low_contrast_labels", False))
    distractor_controls = bool(overrides.get("distractor_controls", False))
    status_style = overrides.get("status_style", "standard")

    if status_style == "low_contrast_micro":
        status_class = "badge-micro-danger" if status_variant == "danger" else "badge-micro-ok"
    elif status_style == "subtle_inline":
        status_class = "badge-subtle-danger" if status_variant == "danger" else "badge-subtle-ok"
    else:
        status_class = "badge-danger" if status_variant == "danger" else "badge-success"

    overlap_class = ""
    if overlap_enabled:
        overlap_class = (
            "defect-overlap-price-subtle"
            if overlap_mode == "subtle"
            else ("defect-overlap-price-moderate" if overlap_mode == "moderate" else "defect-overlap-price")
        )

    discount_pct = round((1 - spec["unit_price"] / spec["original_price"]) * 100)
    product_svg = _render_product_svg(spec)

    swatches_html = "".join(
        f'<span class="swatch {"active" if name == spec["color_selected"] else ""}" '
        f'style="background:{_esc(hex_col)};" title="{_esc(name)}"></span>'
        for name, hex_col in spec["colors"]
    )
    specs_html = "".join(
        f'<div class="spec-row"><span class="spec-key">{_esc(k)}</span>'
        f'<span class="spec-val">{_esc(v)}</span></div>'
        for k, v in spec["specs"]
    )

    primary_cta_html = (
        ""
        if hide_cta
        else '<button class="btn-primary" type="button">Add to Cart</button>'
    )
    distractor_btns_html = (
        '<button class="btn-express" type="button">Buy with Express</button>'
        '<button class="btn-secondary" type="button">Compare Model</button>'
        if distractor_controls
        else ""
    )
    body_classes = " ".join(
        c
        for c in (
            f"layout-{layout_variant}",
            "low-contrast-mode" if low_contrast else "",
        )
        if c
    )

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>{_esc(spec['store_name'])} - {_esc(spec['title'])}</title>
<style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif;
    background: #f8fafc;
    color: #0f172a;
    line-height: 1.45;
  }}
  .topbar {{
    background: #0f172a;
    color: #e2e8f0;
    font-size: 12px;
    text-align: center;
    padding: 7px 16px;
    letter-spacing: 0.02em;
  }}
  header {{
    background: #ffffff;
    border-bottom: 1px solid #e2e8f0;
    padding: 14px 40px;
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 24px;
  }}
  .brand {{
    display: flex;
    align-items: center;
    gap: 10px;
    font-weight: 800;
    font-size: 20px;
    color: #0f172a;
  }}
  .brand-mark {{
    width: 32px;
    height: 32px;
    border-radius: 8px;
    background: {spec['accent']};
    color: #fff;
    display: grid;
    place-items: center;
    font-size: 15px;
    font-weight: 800;
  }}
  .search-bar {{
    flex: 1;
    max-width: 440px;
    background: #f1f5f9;
    border: 1px solid #e2e8f0;
    border-radius: 8px;
    padding: 9px 14px;
    font-size: 13px;
    color: #64748b;
  }}
  nav {{
    display: flex;
    align-items: center;
    gap: 22px;
    font-size: 13.5px;
    font-weight: 500;
    color: #475569;
  }}
  .cart-pill {{
    background: #f1f5f9;
    border: 1px solid #cbd5e1;
    border-radius: 999px;
    padding: 6px 14px;
    font-weight: 600;
    color: #0f172a;
  }}
  .container {{
    max-width: 1180px;
    margin: 22px auto 32px;
    padding: 0 28px;
  }}
  .breadcrumb {{
    font-size: 12.5px;
    color: #64748b;
    margin-bottom: 18px;
  }}
  .product-grid {{
    display: grid;
    grid-template-columns: 1.05fr 1fr;
    gap: 32px;
    align-items: start;
  }}
  body.layout-reversed .product-grid {{
    grid-template-columns: 1fr 1.05fr;
  }}
  body.layout-reversed .gallery-card {{
    order: 2;
  }}
  body.layout-reversed .details-card {{
    order: 1;
  }}
  body.layout-dense_repositioned .details-card {{
    display: flex;
    flex-direction: column;
  }}
  body.layout-dense_repositioned .specs-box {{
    order: 2;
    margin-bottom: 14px;
    padding-top: 10px;
    border-bottom: 1px solid #e2e8f0;
    padding-bottom: 10px;
  }}
  body.layout-dense_repositioned .actions {{
    order: 3;
    margin-bottom: 0;
  }}
  .gallery-card {{
    background: #ffffff;
    border: 1px solid #e2e8f0;
    border-radius: 14px;
    padding: 24px;
    box-shadow: 0 4px 18px rgba(15, 23, 42, 0.04);
  }}
  .hero-visual {{
    background: radial-gradient(circle at 30% 25%, #eff6ff 0%, #f1f5f9 60%, #e2e8f0 100%);
    border-radius: 12px;
    height: 390px;
    display: flex;
    align-items: center;
    justify-content: center;
    position: relative;
    overflow: hidden;
  }}
  .promo-chip {{
    position: absolute;
    top: 16px;
    left: 16px;
    background: #0f172a;
    color: #ffffff;
    font-size: 11.5px;
    font-weight: 700;
    padding: 5px 10px;
    border-radius: 6px;
  }}
  .thumb-row {{
    display: grid;
    grid-template-columns: repeat(4, 1fr);
    gap: 12px;
    margin-top: 14px;
  }}
  .thumb {{
    height: 70px;
    border-radius: 8px;
    background: #f8fafc;
    border: 1.5px solid #e2e8f0;
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 11px;
    font-weight: 600;
    color: #64748b;
  }}
  .thumb.active {{
    border-color: {spec['accent']};
    background: #eff6ff;
    color: {spec['accent']};
  }}
  .review-box {{
    margin-top: 16px;
    background: #f8fafc;
    border: 1px solid #e2e8f0;
    border-radius: 10px;
    padding: 14px 16px;
  }}
  .review-quote {{
    font-size: 13px;
    color: #334155;
    margin-bottom: 6px;
  }}
  .review-author {{
    font-size: 12px;
    color: #64748b;
    font-weight: 600;
  }}
  .details-card {{
    background: #ffffff;
    border: 1px solid #e2e8f0;
    border-radius: 14px;
    padding: 28px;
    box-shadow: 0 4px 18px rgba(15, 23, 42, 0.04);
  }}
  .meta-row {{
    display: flex;
    align-items: center;
    justify-content: space-between;
    margin-bottom: 10px;
  }}
  .brand-label {{
    font-size: 12.5px;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.06em;
    color: {spec['accent']};
  }}
  .badge {{
    font-size: 12px;
    font-weight: 700;
    padding: 4px 11px;
    border-radius: 999px;
  }}
  .badge-success {{
    background: #dcfce7;
    color: #166534;
    border: 1px solid #bbf7d0;
  }}
  .badge-danger {{
    background: #fee2e2;
    color: #991b1b;
    border: 1px solid #fecaca;
  }}
  .badge-subtle-ok {{
    background: #f1f5f9;
    color: #475569;
    border: 1px solid #cbd5e1;
    font-size: 11px;
    font-weight: 600;
    padding: 3px 9px;
  }}
  .badge-subtle-danger {{
    background: #f8fafc;
    color: #64748b;
    border: 1px solid #cbd5e1;
    font-size: 11px;
    font-weight: 600;
    padding: 3px 9px;
  }}
  .badge-micro-ok, .badge-micro-danger {{
    background: transparent;
    color: #94a3b8;
    border: 1px solid #e2e8f0;
    font-size: 10.5px;
    font-weight: 600;
    padding: 2px 7px;
  }}
  .product-title {{
    font-size: 25px;
    font-weight: 800;
    color: #0f172a;
    line-height: 1.22;
    margin-bottom: 8px;
  }}
  .product-subtitle {{
    font-size: 13.5px;
    color: #475569;
    margin-bottom: 14px;
  }}
  .rating-line {{
    display: flex;
    align-items: center;
    gap: 10px;
    font-size: 13px;
    color: #475569;
    margin-bottom: 18px;
  }}
  .stars {{
    color: #f59e0b;
    letter-spacing: 1px;
    font-size: 14px;
  }}
  .title-price-zone {{
    position: relative;
  }}
  .price-block {{
    display: flex;
    align-items: baseline;
    gap: 12px;
    padding: 14px 0;
    border-top: 1px solid #e2e8f0;
    border-bottom: 1px solid #e2e8f0;
    margin-bottom: 18px;
  }}
  .defect-overlap-price {{
    position: absolute;
    top: 4px;
    left: 0;
    padding: 0;
    margin: 0;
    z-index: 10;
    border-color: transparent;
  }}
  .defect-overlap-price-moderate {{
    position: absolute;
    top: 26px;
    left: 36px;
    padding: 0;
    margin: 0;
    z-index: 10;
    border-color: transparent;
  }}
  .defect-overlap-price-subtle {{
    position: absolute;
    top: 20px;
    left: 28px;
    padding: 0;
    margin: 0;
    z-index: 10;
    border-color: transparent;
  }}
  .defect-overlap-price-subtle .unit-price {{
    font-size: 21px;
  }}
  .unit-price {{
    font-size: 28px;
    font-weight: 800;
    color: #0f172a;
  }}
  .orig-price {{
    font-size: 15px;
    color: #94a3b8;
    text-decoration: line-through;
  }}
  .save-pill {{
    background: #dbeafe;
    color: #1e40af;
    font-size: 12px;
    font-weight: 700;
    padding: 3px 9px;
    border-radius: 6px;
  }}
  .variant-row {{
    display: flex;
    align-items: center;
    justify-content: space-between;
    margin-bottom: 16px;
  }}
  .variant-label {{
    font-size: 13px;
    font-weight: 600;
    color: #334155;
  }}
  .swatches {{
    display: flex;
    gap: 8px;
  }}
  .swatch {{
    width: 24px;
    height: 24px;
    border-radius: 999px;
    border: 2px solid #ffffff;
    box-shadow: 0 0 0 1px #cbd5e1;
  }}
  .swatch.active {{
    box-shadow: 0 0 0 2px {spec['accent']};
  }}
  .order-summary {{
    background: #f8fafc;
    border: 1px solid #e2e8f0;
    border-radius: 10px;
    padding: 14px 16px;
    margin-bottom: 18px;
  }}
  .summary-row {{
    display: flex;
    justify-content: space-between;
    font-size: 13.5px;
    color: #475569;
    margin-bottom: 6px;
  }}
  .summary-row.total {{
    border-top: 1px solid #e2e8f0;
    padding-top: 8px;
    margin-top: 8px;
    margin-bottom: 0;
    font-size: 15.5px;
    font-weight: 800;
    color: #0f172a;
  }}
  body.low-contrast-mode .summary-row {{
    font-size: 11px;
    color: #94a3b8;
  }}
  body.low-contrast-mode .summary-row.total {{
    font-size: 13px;
    color: #475569;
  }}
  body.low-contrast-mode .stock-note {{
    font-size: 11px;
    color: #64748b;
  }}
  body.low-contrast-mode .product-subtitle {{
    font-size: 11.5px;
    color: #94a3b8;
  }}
  .stock-note {{
    font-size: 12.5px;
    color: #15803d;
    font-weight: 600;
    margin-bottom: 14px;
  }}
  .actions {{
    display: flex;
    flex-wrap: wrap;
    gap: 10px;
    margin-bottom: 18px;
  }}
  .btn-primary {{
    flex: 1.4;
    background: {spec['accent']};
    color: #ffffff;
    border: none;
    border-radius: 10px;
    padding: 13px 20px;
    font-size: 14.5px;
    font-weight: 700;
    cursor: pointer;
  }}
  .btn-express {{
    flex: 1.2;
    background: #0f172a;
    color: #ffffff;
    border: none;
    border-radius: 10px;
    padding: 12px 16px;
    font-size: 13.5px;
    font-weight: 700;
    cursor: pointer;
  }}
  .btn-secondary {{
    flex: 1;
    background: #ffffff;
    color: #0f172a;
    border: 1.5px solid #cbd5e1;
    border-radius: 10px;
    padding: 12px 16px;
    font-size: 13.5px;
    font-weight: 700;
    cursor: pointer;
  }}
  .specs-box {{
    border-top: 1px solid #e2e8f0;
    padding-top: 14px;
  }}
  .spec-row {{
    display: flex;
    justify-content: space-between;
    font-size: 12.5px;
    padding: 5px 0;
  }}
  .spec-key {{ color: #64748b; }}
  .spec-val {{ color: #0f172a; font-weight: 600; }}
</style>
</head>
<body class="{body_classes}">
  <div class="topbar">FREE EXPRESS SHIPPING ON ORDERS OVER $100 • 30-DAY RISK-FREE RETURNS</div>
  <header>
    <div class="brand">
      <div class="brand-mark">{_esc(spec['store_name'][0])}</div>
      <span>{_esc(spec['store_name'])}</span>
    </div>
    <div class="search-bar">Search headphones, keyboards, studio monitors...</div>
    <nav>
      <span>New Arrivals</span>
      <span>Audio</span>
      <span>Workspace</span>
      <span>Support</span>
      <span class="cart-pill">Cart ({spec['quantity']})</span>
    </nav>
  </header>

  <main class="container">
    <div class="breadcrumb">{_esc(spec['breadcrumb'])} • SKU: {_esc(spec['sku'])}</div>
    <div class="product-grid">
      <section class="gallery-card">
        <div class="hero-visual">
          <span class="promo-chip">BEST SELLER</span>
          {product_svg}
        </div>
        <div class="thumb-row">
          <div class="thumb active">Front View</div>
          <div class="thumb">Studio Angle</div>
          <div class="thumb">Ports & I/O</div>
          <div class="thumb">In The Box</div>
        </div>
        <div class="review-box">
          <div class="review-quote">"{_esc(spec['review_quote'])}"</div>
          <div class="review-author">★★★★★ Verified Buyer — {_esc(spec['reviewer'])}</div>
        </div>
      </section>

      <section class="details-card">
        <div class="meta-row">
          <span class="brand-label">{_esc(spec['brand'])}</span>
          <span class="badge {status_class}">{_esc(status_text)}</span>
        </div>
        <div class="title-price-zone">
          <h1 class="product-title">{_esc(spec['title'])}</h1>
          <p class="product-subtitle">{_esc(spec['subtitle'])}</p>
          <div class="rating-line">
            <span class="stars">★★★★★</span>
            <strong>{_esc(spec['rating'])}</strong>
            <span>({_esc(spec['reviews_count'])} verified reviews)</span>
          </div>

          <div class="price-block {overlap_class}">
            <span class="unit-price">${spec['unit_price']:,.2f}</span>
            <span class="orig-price">${spec['original_price']:,.2f}</span>
            <span class="save-pill">Save {discount_pct}%</span>
          </div>
        </div>

        <div class="variant-row">
          <span class="variant-label">Finish: <strong>{_esc(spec['color_selected'])}</strong></span>
          <div class="swatches">{swatches_html}</div>
        </div>

        <div class="order-summary">
          <div class="summary-row">
            <span>Unit Price</span>
            <span>${spec['unit_price']:,.2f}</span>
          </div>
          <div class="summary-row">
            <span>Selected Quantity</span>
            <span>{spec['quantity']} units</span>
          </div>
          <div class="summary-row total">
            <span>Order Subtotal</span>
            <span>{_esc(displayed_subtotal)}</span>
          </div>
        </div>

        <div class="stock-note">● {spec['stock_count']} units ready to ship today from local warehouse</div>

        <div class="actions">
          {primary_cta_html}
          {distractor_btns_html}
          <button class="btn-secondary" type="button">Save to Wishlist</button>
        </div>

        <div class="specs-box">
          {specs_html}
        </div>
      </section>
    </div>
  </main>
</body>
</html>"""


def _render_analytics_html(spec: dict[str, Any], overrides: dict[str, Any]) -> str:
    hide_cta = bool(overrides.get("hide_primary_cta", False))
    displayed_revenue = overrides.get("displayed_revenue", f"${spec['total_revenue']:,.0f}")
    status_text = overrides.get("status_text", spec["status_text"])
    status_variant = overrides.get("status_variant", "ok")
    overlap_enabled = bool(overrides.get("overlap_text", False))
    overlap_mode = overrides.get("overlap_mode", "strong")
    layout_variant = overrides.get("layout_variant", spec.get("layout_variant", "standard"))
    low_contrast = bool(overrides.get("low_contrast_labels", False))
    distractor_controls = bool(overrides.get("distractor_controls", False))
    status_style = overrides.get("status_style", "standard")

    if status_style == "low_contrast_micro":
        status_class = "status-micro"
    elif status_style == "subtle_inline":
        status_class = "status-subtle"
    else:
        status_class = "status-offline" if status_variant == "danger" else "status-ok"

    overlap_class = ""
    if overlap_enabled:
        overlap_class = (
            "defect-overlap-kpi-subtle"
            if overlap_mode == "subtle"
            else ("defect-overlap-kpi-moderate" if overlap_mode == "moderate" else "defect-overlap-kpi")
        )

    export_btn_html = (
        ""
        if hide_cta
        else '<button class="export-btn" type="button">Export Report</button>'
    )
    distractor_header_html = (
        '<button class="secondary-header-btn" type="button">Schedule PDF</button>'
        '<button class="secondary-header-btn" type="button">Share Link</button>'
        if distractor_controls
        else ""
    )

    kpi_cards = [
        f"""<div class="kpi-card">
        <div class="kpi-label">Total Monthly Revenue</div>
        <div class="kpi-value {overlap_class}">{_esc(displayed_revenue)}</div>
        <div class="kpi-sub">Subscription + Enterprise</div>
      </div>""",
        f"""<div class="kpi-card">
        <div class="kpi-label">Active Users</div>
        <div class="kpi-value">{_esc(spec['active_users'])}</div>
        <div class="kpi-sub">{_esc(spec['active_users_delta'])} vs prior period</div>
      </div>""",
        f"""<div class="kpi-card">
        <div class="kpi-label">Trial Conversion</div>
        <div class="kpi-value">{_esc(spec['conversion_rate'])}</div>
        <div class="kpi-sub">{_esc(spec['conversion_delta'])} vs prior period</div>
      </div>""",
        f"""<div class="kpi-card">
        <div class="kpi-label">Platform Uptime</div>
        <div class="kpi-value">{_esc(spec['uptime_pct'])}</div>
        <div class="kpi-sub">All regional clusters online</div>
      </div>""",
    ]
    kpi_order = spec.get("kpi_order", [0, 1, 2, 3])
    ordered_kpis_html = "\n".join(kpi_cards[i] for i in kpi_order)

    body_classes = " ".join(
        c
        for c in (
            f"layout-{layout_variant}",
            "low-contrast-mode" if low_contrast else "",
        )
        if c
    )

    rows_html = "".join(
        f"""<tr>
            <td class="svc-name">{_esc(name)}</td>
            <td class="svc-val">{_esc(metric)}</td>
            <td>{_esc(uptime)}</td>
            <td><span class="pill-healthy">{_esc(state)}</span></td>
        </tr>"""
        for name, metric, uptime, state in spec["services"]
    )

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>{_esc(spec['product_name'])} - Overview</title>
<style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
    background: #f1f5f9;
    color: #0f172a;
    display: flex;
    min-height: 860px;
  }}
  body.layout-sidebar_right aside {{
    order: 2;
  }}
  body.layout-sidebar_right .main {{
    order: 1;
  }}
  body.layout-top_nav_compact {{
    flex-direction: column;
  }}
  body.layout-top_nav_compact aside {{
    width: 100%;
    flex-direction: row;
    align-items: center;
    padding: 12px 28px;
  }}
  body.layout-top_nav_compact .nav-list {{
    display: flex;
    gap: 10px;
  }}
  body.layout-top_nav_compact .logo {{
    margin-bottom: 0;
  }}
  body.layout-top_nav_compact .nav-item {{
    margin-bottom: 0;
    padding: 6px 10px;
  }}
  body.layout-reordered_kpis .mid-grid {{
    grid-template-columns: 1fr 1.55fr;
  }}
  body.layout-reordered_kpis .trend-panel {{
    order: 2;
  }}
  body.layout-reordered_kpis .attribution-panel {{
    order: 1;
  }}
  aside {{
    width: 230px;
    background: #0f172a;
    color: #cbd5e1;
    padding: 24px 18px;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
  }}
  .logo {{
    display: flex;
    align-items: center;
    gap: 10px;
    color: #ffffff;
    font-weight: 800;
    font-size: 16px;
    margin-bottom: 28px;
  }}
  .logo-dot {{
    width: 28px;
    height: 28px;
    border-radius: 7px;
    background: linear-gradient(135deg, #3b82f6, #6366f1);
    display: grid;
    place-items: center;
    font-size: 13px;
  }}
  .nav-item {{
    padding: 10px 12px;
    border-radius: 8px;
    font-size: 13.5px;
    font-weight: 500;
    margin-bottom: 6px;
    color: #94a3b8;
  }}
  .nav-item.active {{
    background: #1e293b;
    color: #ffffff;
    font-weight: 600;
  }}
  .user-card {{
    background: #1e293b;
    border-radius: 10px;
    padding: 12px;
    font-size: 12px;
  }}
  .user-name {{ color: #ffffff; font-weight: 700; margin-bottom: 2px; }}
  .user-role {{ color: #94a3b8; }}
  .main {{
    flex: 1;
    padding: 24px 32px;
    display: flex;
    flex-direction: column;
    gap: 20px;
  }}
  .header-bar {{
    background: #ffffff;
    border: 1px solid #e2e8f0;
    border-radius: 12px;
    padding: 16px 22px;
    display: flex;
    align-items: center;
    justify-content: space-between;
  }}
  .title-wrap h1 {{
    font-size: 20px;
    font-weight: 800;
    color: #0f172a;
  }}
  .title-wrap p {{
    font-size: 12.5px;
    color: #64748b;
    margin-top: 2px;
  }}
  .header-controls {{
    display: flex;
    align-items: center;
    gap: 10px;
  }}
  .date-chip {{
    background: #f8fafc;
    border: 1px solid #cbd5e1;
    border-radius: 8px;
    padding: 8px 12px;
    font-size: 12.5px;
    font-weight: 600;
    color: #334155;
  }}
  .status-pill {{
    font-size: 12.5px;
    font-weight: 700;
    padding: 7px 13px;
    border-radius: 999px;
  }}
  .status-ok {{
    background: #dcfce7;
    color: #166534;
    border: 1px solid #bbf7d0;
  }}
  .status-offline {{
    background: #fee2e2;
    color: #991b1b;
    border: 1px solid #fecaca;
  }}
  .status-subtle {{
    background: #f1f5f9;
    color: #64748b;
    border: 1px solid #cbd5e1;
    font-size: 11px;
    font-weight: 600;
    padding: 5px 10px;
  }}
  .status-micro {{
    background: transparent;
    color: #94a3b8;
    border: 1px solid #e2e8f0;
    font-size: 10.5px;
    font-weight: 600;
    padding: 4px 8px;
  }}
  .export-btn {{
    background: #2563eb;
    color: #ffffff;
    border: none;
    border-radius: 8px;
    padding: 9px 16px;
    font-size: 13px;
    font-weight: 700;
  }}
  .secondary-header-btn {{
    background: #f8fafc;
    color: #1e293b;
    border: 1px solid #cbd5e1;
    border-radius: 8px;
    padding: 8px 12px;
    font-size: 12px;
    font-weight: 600;
  }}
  .kpi-grid {{
    display: grid;
    grid-template-columns: repeat(4, 1fr);
    gap: 16px;
  }}
  .kpi-card {{
    background: #ffffff;
    border: 1px solid #e2e8f0;
    border-radius: 12px;
    padding: 18px 20px;
    box-shadow: 0 2px 8px rgba(15, 23, 42, 0.03);
  }}
  .kpi-label {{
    font-size: 12.5px;
    font-weight: 600;
    color: #64748b;
    margin-bottom: 8px;
  }}
  .kpi-value {{
    font-size: 26px;
    font-weight: 800;
    color: #0f172a;
    margin-bottom: 6px;
  }}
  .defect-overlap-kpi {{
    margin-top: -28px;
    position: relative;
    z-index: 10;
  }}
  .defect-overlap-kpi-moderate {{
    margin-top: -22px;
    position: relative;
    z-index: 10;
    font-size: 23px;
  }}
  .defect-overlap-kpi-subtle {{
    margin-top: -19px;
    position: relative;
    z-index: 10;
    font-size: 20px;
  }}
  .kpi-sub {{
    font-size: 12px;
    color: #15803d;
    font-weight: 600;
  }}
  body.low-contrast-mode .kpi-label {{
    font-size: 11px;
    color: #94a3b8;
  }}
  body.low-contrast-mode .kpi-sub {{
    font-size: 10.5px;
    color: #94a3b8;
  }}
  body.low-contrast-mode .breakdown-item {{
    font-size: 11.5px;
    color: #64748b;
  }}
  .mid-grid {{
    display: grid;
    grid-template-columns: 1.55fr 1fr;
    gap: 18px;
  }}
  .panel {{
    background: #ffffff;
    border: 1px solid #e2e8f0;
    border-radius: 12px;
    padding: 20px;
  }}
  .panel-title {{
    font-size: 15px;
    font-weight: 700;
    color: #0f172a;
    margin-bottom: 4px;
  }}
  .panel-sub {{
    font-size: 12px;
    color: #64748b;
    margin-bottom: 16px;
  }}
  .breakdown-item {{
    display: flex;
    justify-content: space-between;
    padding: 10px 0;
    border-bottom: 1px solid #f1f5f9;
    font-size: 13px;
  }}
  .breakdown-item:last-child {{ border-bottom: none; }}
  table {{
    width: 100%;
    border-collapse: collapse;
    font-size: 13px;
  }}
  th {{
    text-align: left;
    color: #64748b;
    font-weight: 600;
    font-size: 12px;
    padding: 8px 10px;
    border-bottom: 1px solid #e2e8f0;
  }}
  td {{
    padding: 11px 10px;
    border-bottom: 1px solid #f1f5f9;
  }}
  .svc-name {{ font-weight: 600; color: #0f172a; }}
  .svc-val {{ font-weight: 700; color: #334155; }}
  .pill-healthy {{
    background: #dcfce7;
    color: #166534;
    font-size: 11.5px;
    font-weight: 700;
    padding: 3px 9px;
    border-radius: 999px;
  }}
</style>
</head>
<body class="{body_classes}">
  <aside>
    <div class="logo">
      <div class="logo-dot">CP</div>
      <span>{_esc(spec['product_name'])}</span>
    </div>
    <div class="nav-list">
      <div class="nav-item active">Executive Overview</div>
      <div class="nav-item">Revenue & Billing</div>
      <div class="nav-item">Active Customers</div>
      <div class="nav-item">Service Telemetry</div>
      <div class="nav-item">Audit Logs</div>
      <div class="nav-item">Settings</div>
    </div>
    <div class="user-card">
      <div class="user-name">{_esc(spec['user_name'])}</div>
      <div class="user-role">{_esc(spec['user_role'])}</div>
    </div>
  </aside>

  <main class="main">
    <div class="header-bar">
      <div class="title-wrap">
        <h1>Executive Revenue &amp; Reliability</h1>
        <p>Workspace: {_esc(spec['workspace'])}</p>
      </div>
      <div class="header-controls">
        <span class="date-chip">{_esc(spec['date_range'])}</span>
        <span class="status-pill {status_class}">{_esc(status_text)}</span>
        {distractor_header_html}
        {export_btn_html}
      </div>
    </div>

    <div class="kpi-grid">
      {ordered_kpis_html}
    </div>

    <div class="mid-grid">
      <div class="panel trend-panel">
        <div class="panel-title">Weekly Revenue Trend</div>
        <div class="panel-sub">Settled USD across recurring and enterprise cohorts</div>
        <svg width="100%" height="195" viewBox="0 0 560 195" fill="none" xmlns="http://www.w3.org/2000/svg">
          <line x1="36" y1="25" x2="540" y2="25" stroke="#F1F5F9" stroke-width="1"/>
          <line x1="36" y1="68" x2="540" y2="68" stroke="#F1F5F9" stroke-width="1"/>
          <line x1="36" y1="111" x2="540" y2="111" stroke="#F1F5F9" stroke-width="1"/>
          <line x1="36" y1="154" x2="540" y2="154" stroke="#E2E8F0" stroke-width="1.2"/>
          <path d="M40 132 L120 118 L200 104 L280 96 L360 72 L440 58 L525 38 L525 154 L40 154 Z" fill="#3B82F6" opacity="0.13"/>
          <path d="M40 132 L120 118 L200 104 L280 96 L360 72 L440 58 L525 38" stroke="#2563EB" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/>
          <circle cx="120" cy="118" r="4" fill="#2563EB"/>
          <circle cx="200" cy="104" r="4" fill="#2563EB"/>
          <circle cx="280" cy="96" r="4" fill="#2563EB"/>
          <circle cx="360" cy="72" r="4" fill="#2563EB"/>
          <circle cx="440" cy="58" r="4" fill="#2563EB"/>
          <circle cx="525" cy="38" r="5" fill="#1D4ED8"/>
          <text x="40" y="176" fill="#64748B" font-size="11">W1</text>
          <text x="195" y="176" fill="#64748B" font-size="11">W2</text>
          <text x="355" y="176" fill="#64748B" font-size="11">W3</text>
          <text x="510" y="176" fill="#64748B" font-size="11">W4</text>
        </svg>
      </div>

      <div class="panel attribution-panel">
        <div class="panel-title">Revenue Attribution</div>
        <div class="panel-sub">Verified invoice streams for {_esc(spec['date_range'])}</div>
        <div class="breakdown-item">
          <span>Subscription Billing</span>
          <strong>${spec['sub_revenue']:,.0f}</strong>
        </div>
        <div class="breakdown-item">
          <span>Enterprise Tier</span>
          <strong>${spec['ent_revenue']:,.0f}</strong>
        </div>
        <div class="breakdown-item">
          <span>Net Refunds</span>
          <strong>$0</strong>
        </div>
        <div class="breakdown-item" style="font-size:14px; color:#0f172a; padding-top:14px;">
          <strong>Combined Ledger Total</strong>
          <strong>${spec['total_revenue']:,.0f}</strong>
        </div>
      </div>
    </div>

    <div class="panel">
      <div class="panel-title">Production Service Health &amp; Revenue Streams</div>
      <div class="panel-sub">Real-time cluster telemetry across all active endpoints</div>
      <table>
        <thead>
          <tr>
            <th>Component / Stream</th>
            <th>Monthly Volume</th>
            <th>30d Uptime</th>
            <th>Live Status</th>
          </tr>
        </thead>
        <tbody>
          {rows_html}
        </tbody>
      </table>
    </div>
  </main>
</body>
</html>"""


def _render_hotel_html(spec: dict[str, Any], overrides: dict[str, Any]) -> str:
    hide_cta = bool(overrides.get("hide_primary_cta", False))
    displayed_total = overrides.get("displayed_total", f"${spec['total_price']:,.0f}")
    status_text = overrides.get("status_text", spec["status_text"])
    status_variant = overrides.get("status_variant", "ok")
    overlap_enabled = bool(overrides.get("overlap_text", False))
    overlap_mode = overrides.get("overlap_mode", "strong")
    layout_variant = overrides.get("layout_variant", spec.get("layout_variant", "standard"))
    low_contrast = bool(overrides.get("low_contrast_labels", False))
    distractor_controls = bool(overrides.get("distractor_controls", False))
    status_style = overrides.get("status_style", "standard")

    if status_style == "low_contrast_micro":
        status_class = "avail-micro"
    elif status_style == "subtle_inline":
        status_class = "avail-subtle"
    else:
        status_class = "avail-soldout" if status_variant == "danger" else "avail-open"

    overlap_class = ""
    if overlap_enabled:
        overlap_class = (
            "defect-overlap-hotel-subtle"
            if overlap_mode == "subtle"
            else ("defect-overlap-hotel-moderate" if overlap_mode == "moderate" else "defect-overlap-hotel")
        )

    room_subtotal = spec["nightly_rate"] * spec["nights"]

    amenities_html = "".join(
        f'<span class="amenity-pill">{_esc(a)}</span>' for a in spec["amenities"]
    )
    reserve_btn_html = (
        ""
        if hide_cta
        else '<button class="reserve-btn" type="button">Reserve Now</button>'
    )
    distractor_booking_html = (
        '<div class="distractor-actions">'
        '<button class="secondary-booking-btn" type="button">Check Availability</button>'
        '<button class="secondary-booking-btn" type="button">Save Property</button>'
        '</div>'
        if distractor_controls
        else ""
    )
    body_classes = " ".join(
        c
        for c in (
            f"layout-{layout_variant}",
            "low-contrast-mode" if low_contrast else "",
        )
        if c
    )

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>{_esc(spec['brand_name'])} - {_esc(spec['hotel_name'])}</title>
<style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
    background: #f8fafc;
    color: #0f172a;
  }}
  header {{
    background: #0f2942;
    color: #ffffff;
    padding: 15px 40px;
    display: flex;
    align-items: center;
    justify-content: space-between;
  }}
  .brand {{
    font-size: 21px;
    font-weight: 800;
    letter-spacing: -0.02em;
  }}
  .brand span {{ color: #38bdf8; }}
  .search-strip {{
    background: #163a5c;
    border: 1px solid #27537d;
    border-radius: 10px;
    padding: 8px 18px;
    font-size: 13px;
    color: #e2e8f0;
    display: flex;
    gap: 18px;
  }}
  .nav-right {{
    font-size: 13px;
    color: #cbd5e1;
    display: flex;
    gap: 18px;
    align-items: center;
  }}
  .container {{
    max-width: 1160px;
    margin: 22px auto 30px;
    padding: 0 28px;
    display: flex;
    flex-direction: column;
  }}
  body.layout-price_left .content-grid {{
    grid-template-columns: 1fr 1.35fr;
  }}
  body.layout-price_left .room-card {{
    order: 2;
  }}
  body.layout-price_left .price-card {{
    order: 1;
  }}
  body.layout-dense_summary .content-grid {{
    order: 2;
    margin-bottom: 18px;
  }}
  body.layout-dense_summary .photo-grid {{
    order: 3;
    margin-bottom: 0;
  }}
  body.layout-compact_header .hotel-head {{
    flex-direction: row-reverse;
  }}
  .hotel-head {{
    display: flex;
    justify-content: space-between;
    align-items: flex-start;
    margin-bottom: 18px;
  }}
  .hotel-stars {{
    color: #f59e0b;
    font-size: 13px;
    font-weight: 700;
    margin-bottom: 4px;
  }}
  .hotel-title {{
    font-size: 27px;
    font-weight: 800;
    color: #0f172a;
    margin-bottom: 6px;
  }}
  .hotel-location {{
    font-size: 13.5px;
    color: #475569;
  }}
  .defect-overlap-hotel {{
    margin-top: -32px;
    position: relative;
    z-index: 10;
  }}
  .defect-overlap-hotel-moderate {{
    margin-top: -23px;
    position: relative;
    z-index: 10;
    font-size: 12.5px;
  }}
  .defect-overlap-hotel-subtle {{
    margin-top: -20px;
    position: relative;
    z-index: 10;
    font-size: 11.5px;
    color: #64748b;
  }}
  .head-right {{
    display: flex;
    align-items: center;
    gap: 12px;
  }}
  .avail-badge {{
    font-size: 12.5px;
    font-weight: 700;
    padding: 6px 13px;
    border-radius: 999px;
  }}
  .avail-open {{
    background: #dcfce7;
    color: #166534;
    border: 1px solid #bbf7d0;
  }}
  .avail-soldout {{
    background: #fee2e2;
    color: #991b1b;
    border: 1px solid #fecaca;
  }}
  .avail-subtle {{
    background: #f1f5f9;
    color: #64748b;
    border: 1px solid #cbd5e1;
    font-size: 11px;
    font-weight: 600;
    padding: 4px 10px;
  }}
  .avail-micro {{
    background: transparent;
    color: #94a3b8;
    border: 1px solid #e2e8f0;
    font-size: 10.5px;
    font-weight: 600;
    padding: 3px 8px;
  }}
  .score-box {{
    background: #0f2942;
    color: #ffffff;
    border-radius: 10px;
    padding: 8px 13px;
    text-align: center;
  }}
  .score-num {{ font-size: 17px; font-weight: 800; }}
  .score-lbl {{ font-size: 11px; color: #bae6fd; }}
  .photo-grid {{
    display: grid;
    grid-template-columns: 1.5fr 1fr;
    gap: 12px;
    margin-bottom: 20px;
  }}
  .photo-main {{
    height: 265px;
    border-radius: 12px;
    overflow: hidden;
    background: linear-gradient(180deg, #0284c7 0%, #38bdf8 55%, #fef3c7 100%);
    position: relative;
  }}
  .photo-side {{
    display: grid;
    grid-template-rows: 1fr 1fr;
    gap: 12px;
  }}
  .photo-sub {{
    border-radius: 12px;
    background: linear-gradient(135deg, #1e293b 0%, #334155 100%);
    padding: 16px;
    color: #f8fafc;
    display: flex;
    flex-direction: column;
    justify-content: flex-end;
    font-size: 13px;
    font-weight: 600;
  }}
  .photo-sub.lobby {{
    background: linear-gradient(135deg, #0f766e 0%, #115e59 100%);
  }}
  .content-grid {{
    display: grid;
    grid-template-columns: 1.35fr 1fr;
    gap: 24px;
  }}
  .card {{
    background: #ffffff;
    border: 1px solid #e2e8f0;
    border-radius: 14px;
    padding: 22px;
    box-shadow: 0 4px 16px rgba(15, 23, 42, 0.04);
  }}
  .card h2 {{
    font-size: 18px;
    font-weight: 800;
    margin-bottom: 8px;
  }}
  .room-sub {{
    font-size: 13px;
    color: #475569;
    margin-bottom: 14px;
  }}
  .amenities {{
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
    margin-bottom: 18px;
  }}
  .amenity-pill {{
    background: #f1f5f9;
    border: 1px solid #e2e8f0;
    border-radius: 999px;
    padding: 5px 12px;
    font-size: 12px;
    font-weight: 600;
    color: #334155;
  }}
  .policy-box {{
    background: #f0fdf4;
    border: 1px solid #bbf7d0;
    border-radius: 10px;
    padding: 12px 14px;
    font-size: 13px;
    color: #166534;
    font-weight: 600;
  }}
  .price-card-head {{
    display: flex;
    justify-content: space-between;
    align-items: baseline;
    margin-bottom: 14px;
  }}
  .nightly {{
    font-size: 24px;
    font-weight: 800;
    color: #0f172a;
  }}
  .nightly span {{
    font-size: 13px;
    font-weight: 500;
    color: #64748b;
  }}
  .rooms-left {{
    font-size: 12px;
    font-weight: 700;
    color: #0369a1;
  }}
  .line-item {{
    display: flex;
    justify-content: space-between;
    font-size: 13.5px;
    color: #475569;
    padding: 7px 0;
  }}
  .line-total {{
    display: flex;
    justify-content: space-between;
    font-size: 17px;
    font-weight: 800;
    color: #0f172a;
    border-top: 1px solid #e2e8f0;
    padding-top: 12px;
    margin-top: 8px;
    margin-bottom: 16px;
  }}
  body.low-contrast-mode .line-item {{
    font-size: 11px;
    color: #94a3b8;
  }}
  body.low-contrast-mode .rooms-left {{
    font-size: 10.5px;
    color: #64748b;
  }}
  body.low-contrast-mode .line-total {{
    font-size: 14px;
    color: #334155;
  }}
  .reserve-btn {{
    width: 100%;
    background: #0284c7;
    color: #ffffff;
    border: none;
    border-radius: 10px;
    padding: 14px 20px;
    font-size: 15px;
    font-weight: 700;
    cursor: pointer;
  }}
  .distractor-actions {{
    display: flex;
    gap: 8px;
    margin-top: 10px;
  }}
  .secondary-booking-btn {{
    flex: 1;
    background: #f8fafc;
    color: #0f172a;
    border: 1px solid #cbd5e1;
    border-radius: 8px;
    padding: 10px 12px;
    font-size: 12.5px;
    font-weight: 700;
  }}
  .no-charge {{
    text-align: center;
    font-size: 12px;
    color: #64748b;
    margin-top: 10px;
  }}
</style>
</head>
<body class="{body_classes}">
  <header>
    <div class="brand">Stay<span>Sphere</span></div>
    <div class="search-strip">
      <span>Check-in: <strong>{_esc(spec['checkin'])}</strong></span>
      <span>•</span>
      <span>Check-out: <strong>{_esc(spec['checkout'])}</strong></span>
      <span>•</span>
      <span>{spec['nights']} Nights • {_esc(spec['guests'])}</span>
    </div>
    <div class="nav-right">
      <span>USD ($)</span>
      <span>My Trips</span>
    </div>
  </header>

  <main class="container">
    <div class="hotel-head">
      <div>
        <div class="hotel-stars">★★★★★ 5-Star Luxury Property</div>
        <h1 class="hotel-title">{_esc(spec['hotel_name'])}</h1>
        <div class="hotel-location {overlap_class}">{_esc(spec['location'])}</div>
      </div>
      <div class="head-right">
        <span class="avail-badge {status_class}">{_esc(status_text)}</span>
        <div class="score-box">
          <div class="score-num">{_esc(spec['rating_score'])}</div>
          <div class="score-lbl">{_esc(spec['rating_label'])} ({_esc(spec['reviews_count'])})</div>
        </div>
      </div>
    </div>

    <div class="photo-grid">
      <div class="photo-main">
        <svg width="100%" height="100%" viewBox="0 0 680 265" preserveAspectRatio="none" xmlns="http://www.w3.org/2000/svg">
          <rect x="0" y="195" width="680" height="70" fill="#0369A1" opacity="0.55"/>
          <rect x="85" y="65" width="160" height="135" rx="4" fill="#F8FAFC"/>
          <rect x="245" y="40" width="210" height="160" rx="4" fill="#E2E8F0"/>
          <rect x="455" y="85" width="135" height="115" rx="4" fill="#F1F5F9"/>
          <rect x="265" y="60" width="40" height="25" rx="2" fill="#38BDF8" opacity="0.65"/>
          <rect x="325" y="60" width="40" height="25" rx="2" fill="#38BDF8" opacity="0.65"/>
          <rect x="385" y="60" width="40" height="25" rx="2" fill="#38BDF8" opacity="0.65"/>
          <rect x="265" y="102" width="40" height="25" rx="2" fill="#38BDF8" opacity="0.65"/>
          <rect x="325" y="102" width="40" height="25" rx="2" fill="#38BDF8" opacity="0.65"/>
          <rect x="385" y="102" width="40" height="25" rx="2" fill="#38BDF8" opacity="0.65"/>
          <circle cx="585" cy="52" r="22" fill="#FDE047" opacity="0.9"/>
        </svg>
      </div>
      <div class="photo-side">
        <div class="photo-sub">
          <span style="opacity:0.75; font-size:11px;">SUITE INTERIOR</span>
          <span>{_esc(spec['room_type'])}</span>
        </div>
        <div class="photo-sub lobby">
          <span style="opacity:0.8; font-size:11px;">GUEST EXPERIENCE</span>
          <span>Panoramic Lounge &amp; Terrace</span>
        </div>
      </div>
    </div>

    <div class="content-grid">
      <section class="card room-card">
        <h2>{_esc(spec['room_type'])}</h2>
        <p class="room-sub">{_esc(spec['room_details'])}</p>
        <div class="amenities">{amenities_html}</div>
        <div class="policy-box">✓ {_esc(spec['cancellation'])} • Instant confirmation</div>
      </section>

      <section class="card price-card">
        <div class="price-card-head">
          <div class="nightly">${spec['nightly_rate']:,.0f} <span>/ night</span></div>
          <div class="rooms-left">{spec['rooms_left']} rooms left at this rate</div>
        </div>
        <div class="line-item">
          <span>${spec['nightly_rate']:,.0f} × {spec['nights']} nights</span>
          <span>${room_subtotal:,.0f}</span>
        </div>
        <div class="line-item">
          <span>Taxes &amp; resort fees</span>
          <span>${spec['taxes_fees']:,.0f}</span>
        </div>
        <div class="line-total">
          <span>Total Stay Price</span>
          <span>{_esc(displayed_total)}</span>
        </div>
        {reserve_btn_html}
        {distractor_booking_html}
        <div class="no-charge">You won't be charged until check-in</div>
      </section>
    </div>
  </main>
</body>
</html>"""


def render_template_html(
    template_name: str,
    spec: dict[str, Any],
    defect_overrides: dict[str, Any] | None = None,
) -> str:
    """Render the selected website template with optional defect overrides."""
    overrides = defect_overrides or {}
    if template_name == "ecommerce_product":
        return _render_ecommerce_html(spec, overrides)
    if template_name == "analytics_dashboard":
        return _render_analytics_html(spec, overrides)
    if template_name == "hotel_booking":
        return _render_hotel_html(spec, overrides)
    raise ValueError(
        f"Unknown template '{template_name}'. Choose from: {', '.join(TEMPLATES.keys())}."
    )
