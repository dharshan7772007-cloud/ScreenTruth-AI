"""Reusable Graphite Black + Electric Orange SaaS theme and UI components for ScreenTruth AI."""

from __future__ import annotations

import html
from typing import Any

import altair as alt
import pandas as pd
import streamlit as st

BRAND_NAME = "ScreenTruth AI"
BRAND_TAGLINE = "See the Bug. Prove the Truth."

PALETTE = {
    "bg_canvas": "#09090b",
    "bg_sidebar": "#0c0c0f",
    "bg_surface": "#121216",
    "bg_elevated": "#18181d",
    "border_subtle": "rgba(255, 255, 255, 0.08)",
    "border_strong": "rgba(255, 255, 255, 0.15)",
    "orange_primary": "#ff5a1f",
    "orange_bright": "#ff7838",
    "amber_accent": "#f59e0b",
    "text_primary": "#fafaf9",
    "text_secondary": "#a1a1aa",
    "text_muted": "#71717a",
    "emerald": "#10b981",
    "crimson": "#ef4444",
}

VERDICT_STYLES: dict[str, dict[str, str]] = {
    "CORRECT": {
        "label": "CORRECT",
        "fg": "#34d399",
        "bg": "rgba(16, 185, 129, 0.14)",
        "border": "rgba(52, 211, 153, 0.38)",
    },
    "INCORRECT": {
        "label": "INCORRECT",
        "fg": "#f87171",
        "bg": "rgba(239, 68, 68, 0.15)",
        "border": "rgba(248, 113, 113, 0.40)",
    },
    "AMBIGUOUS": {
        "label": "AMBIGUOUS",
        "fg": "#fbbf24",
        "bg": "rgba(245, 158, 11, 0.15)",
        "border": "rgba(251, 191, 36, 0.42)",
    },
    "API_ERROR": {
        "label": "API_ERROR",
        "fg": "#fb923c",
        "bg": "rgba(255, 90, 31, 0.16)",
        "border": "rgba(251, 146, 60, 0.45)",
    },
    "SYSTEM_ERROR": {
        "label": "SYSTEM_ERROR",
        "fg": "#e4e4e7",
        "bg": "rgba(161, 161, 170, 0.16)",
        "border": "rgba(212, 212, 216, 0.36)",
    },
    "UNGRADED": {
        "label": "UNGRADED",
        "fg": "#a1a1aa",
        "bg": "rgba(113, 113, 122, 0.16)",
        "border": "rgba(161, 161, 170, 0.32)",
    },
}

_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&family=JetBrains+Mono:wght@400;500;600;700&display=swap');

:root {
    --st-bg: #09090b;
    --st-sidebar: #0c0c0f;
    --st-surface: #121216;
    --st-elevated: #18181d;
    --st-border: rgba(255, 255, 255, 0.08);
    --st-orange: #ff5a1f;
    --st-orange-soft: rgba(255, 90, 31, 0.14);
    --st-orange-border: rgba(255, 90, 31, 0.38);
    --st-text: #fafaf9;
    --st-muted: #a1a1aa;
}

html, body, [class*="css"] {
    font-family: 'Inter', system-ui, -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
}

.stApp {
    background:
        radial-gradient(ellipse 65% 38% at 14% -4%, rgba(255, 90, 31, 0.12) 0%, transparent 62%),
        radial-gradient(ellipse 48% 30% at 88% 2%, rgba(245, 158, 11, 0.06) 0%, transparent 58%),
        #09090b;
    color: #fafaf9;
}

.block-container {
    max-width: 1420px;
    padding-top: 1.25rem;
    padding-bottom: 2.75rem;
}

section[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #0d0d11 0%, #09090b 100%) !important;
    border-right: 1px solid rgba(255, 255, 255, 0.08);
}
section[data-testid="stSidebar"] .block-container {
    padding-top: 0.78rem;
    padding-bottom: 0.9rem;
}

.st-side-brand {
    display: flex;
    align-items: center;
    gap: 0.68rem;
    padding: 0.62rem 0.78rem;
    border-radius: 11px;
    background: linear-gradient(135deg, rgba(24, 24, 29, 0.96) 0%, rgba(18, 18, 22, 0.95) 100%);
    border: 1px solid rgba(255, 90, 31, 0.28);
    margin-bottom: 0.65rem;
    box-shadow: 0 6px 18px rgba(0, 0, 0, 0.4);
}
.st-logo-mark {
    width: 34px;
    height: 34px;
    border-radius: 9px;
    background: linear-gradient(135deg, #ff5a1f 0%, #ea580c 58%, #f59e0b 100%);
    display: flex;
    align-items: center;
    justify-content: center;
    color: #09090b;
    font-weight: 800;
    font-size: 0.88rem;
    letter-spacing: 0.04em;
    box-shadow: 0 4px 14px rgba(255, 90, 31, 0.34);
    flex-shrink: 0;
}
.st-side-title {
    margin: 0;
    font-size: 0.96rem;
    font-weight: 750;
    color: #fafaf9;
    letter-spacing: -0.01em;
}
.st-side-sub {
    margin: 0.06rem 0 0 0;
    font-size: 0.71rem;
    color: #a1a1aa;
}
.st-side-group-label {
    font-size: 0.65rem;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.09em;
    color: #71717a;
    margin: 0.62rem 0 0.32rem 0;
}
.st-side-status-row {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 0.45rem;
    padding: 0.36rem 0.64rem;
    border-radius: 8px;
    background: rgba(24, 24, 29, 0.75);
    border: 1px solid rgba(255, 255, 255, 0.06);
    margin-bottom: 0.28rem;
    font-size: 0.76rem;
}
.st-side-status-key {
    color: #a1a1aa;
    font-weight: 500;
}
.st-side-status-val {
    color: #fafaf9;
    font-weight: 600;
    font-family: 'JetBrains Mono', ui-monospace, monospace;
    font-size: 0.72rem;
}
.st-dot-ok {
    display: inline-block;
    width: 7px;
    height: 7px;
    border-radius: 50%;
    background: #10b981;
    box-shadow: 0 0 8px rgba(16, 185, 129, 0.7);
    margin-right: 0.35rem;
}
.st-dot-warn {
    display: inline-block;
    width: 7px;
    height: 7px;
    border-radius: 50%;
    background: #ff5a1f;
    box-shadow: 0 0 8px rgba(255, 90, 31, 0.7);
    margin-right: 0.35rem;
}
.st-side-nav-card {
    padding: 0.42rem 0.65rem;
    border-radius: 8px;
    background: rgba(18, 18, 22, 0.85);
    border: 1px solid rgba(255, 255, 255, 0.06);
    border-left: 2px solid rgba(255, 90, 31, 0.55);
    margin-bottom: 0.32rem;
}
.st-side-nav-title {
    font-size: 0.76rem;
    font-weight: 650;
    color: #fafaf9;
    margin: 0;
}
.st-side-nav-desc {
    font-size: 0.69rem;
    color: #a1a1aa;
    margin: 0.1rem 0 0 0;
    line-height: 1.3;
}

.st-hero {
    background: linear-gradient(135deg, #141418 0%, #101014 55%, #181412 100%);
    border: 1px solid rgba(255, 255, 255, 0.09);
    border-top: 1px solid rgba(255, 90, 31, 0.38);
    border-radius: 14px;
    padding: 1.05rem 1.38rem;
    margin-bottom: 0.7rem;
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    justify-content: space-between;
    gap: 0.9rem;
    box-shadow: 0 12px 32px rgba(0, 0, 0, 0.5);
}
.st-hero-left {
    display: flex;
    align-items: center;
    gap: 0.9rem;
}
.st-hero-emblem {
    width: 44px;
    height: 44px;
    border-radius: 11px;
    background: linear-gradient(135deg, #ff5a1f 0%, #ea580c 60%, #f59e0b 100%);
    display: flex;
    align-items: center;
    justify-content: center;
    color: #09090b;
    box-shadow: 0 8px 20px rgba(255, 90, 31, 0.34);
    flex-shrink: 0;
}
.st-hero-title-row {
    display: flex;
    align-items: center;
    gap: 0.58rem;
    flex-wrap: wrap;
}
.st-hero-title {
    margin: 0;
    font-size: 1.48rem;
    font-weight: 800;
    letter-spacing: -0.025em;
    color: #fafaf9;
    line-height: 1.15;
}
.st-hero-version {
    font-family: 'JetBrains Mono', ui-monospace, monospace;
    font-size: 0.67rem;
    font-weight: 700;
    padding: 0.15rem 0.48rem;
    border-radius: 999px;
    background: rgba(255, 90, 31, 0.14);
    border: 1px solid rgba(255, 90, 31, 0.38);
    color: #ff8a4c;
    letter-spacing: 0.04em;
    text-transform: uppercase;
}
.st-hero-tagline {
    margin: 0.18rem 0 0 0;
    font-size: 0.88rem;
    color: #a1a1aa;
}
.st-hero-badges {
    display: flex;
    flex-wrap: wrap;
    gap: 0.42rem;
}
.st-pill {
    display: inline-flex;
    align-items: center;
    gap: 0.36rem;
    padding: 0.28rem 0.66rem;
    border-radius: 999px;
    font-size: 0.74rem;
    font-weight: 600;
    letter-spacing: 0.015em;
    background: rgba(24, 24, 29, 0.92);
    border: 1px solid rgba(255, 255, 255, 0.10);
    color: #d4d4d8;
}
.st-pill-orange {
    background: rgba(255, 90, 31, 0.14);
    border-color: rgba(255, 90, 31, 0.40);
    color: #ff9a62;
}
.st-pill-live {
    background: rgba(16, 185, 129, 0.12);
    border-color: rgba(52, 211, 153, 0.34);
    color: #6ee7b7;
}

.st-workflow-shell {
    background: rgba(18, 18, 22, 0.92);
    border: 1px solid rgba(255, 255, 255, 0.07);
    border-radius: 12px;
    padding: 0.68rem 1rem;
    margin-bottom: 0.82rem;
}
.st-workflow-steps {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 0.45rem;
}
.st-workflow-step {
    display: inline-flex;
    align-items: center;
    gap: 0.4rem;
    padding: 0.28rem 0.68rem;
    border-radius: 8px;
    background: #17171d;
    border: 1px solid rgba(255, 255, 255, 0.08);
    font-size: 0.78rem;
    font-weight: 600;
    color: #f4f4f5;
}
.st-workflow-num {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    width: 18px;
    height: 18px;
    border-radius: 50%;
    background: rgba(255, 90, 31, 0.18);
    border: 1px solid rgba(255, 90, 31, 0.45);
    color: #ff8a4c;
    font-family: 'JetBrains Mono', ui-monospace, monospace;
    font-size: 0.68rem;
    font-weight: 700;
}
.st-workflow-arrow {
    color: #ff5a1f;
    font-weight: 700;
    font-size: 0.9rem;
}
.st-workflow-note {
    margin: 0.42rem 0 0 0;
    font-size: 0.76rem;
    color: #a1a1aa;
}
.st-workflow-note strong {
    color: #ff9a62;
    font-weight: 600;
}

.st-section-head {
    margin: 0.15rem 0 0.85rem 0;
    padding-bottom: 0.58rem;
    border-bottom: 1px solid rgba(255, 255, 255, 0.06);
}
.st-section-top {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    justify-content: space-between;
    gap: 0.6rem;
}
.st-section-title {
    font-size: 1.14rem;
    font-weight: 750;
    color: #fafaf9;
    letter-spacing: -0.015em;
    margin: 0;
    display: flex;
    align-items: center;
    gap: 0.48rem;
}
.st-section-accent-bar {
    display: inline-block;
    width: 4px;
    height: 17px;
    margin-right: 0.55rem;
    flex-shrink: 0;
    border-radius: 3px;
    background: linear-gradient(180deg, #ff5a1f 0%, #f59e0b 100%);
}
.st-section-sub {
    font-size: 0.84rem;
    color: #a1a1aa;
    margin: 0.24rem 0 0 0;
}
.st-engine-badge {
    display: inline-flex;
    align-items: center;
    gap: 0.4rem;
    padding: 0.24rem 0.66rem;
    border-radius: 999px;
    background: rgba(255, 90, 31, 0.12);
    border: 1px solid rgba(255, 90, 31, 0.36);
    color: #ff9a62;
    font-family: 'JetBrains Mono', ui-monospace, monospace;
    font-size: 0.73rem;
    font-weight: 650;
}
.st-engine-desc {
    font-size: 0.78rem;
    color: #a1a1aa;
    margin: 0.3rem 0 0 0;
}

.st-task-id-bar {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    justify-content: space-between;
    gap: 0.6rem;
    padding: 0.58rem 0.86rem;
    border-radius: 10px;
    background: #17171c;
    border: 1px solid rgba(255, 255, 255, 0.08);
    border-left: 3px solid #ff5a1f;
    margin-bottom: 0.75rem;
}
.st-task-id-label {
    font-size: 0.68rem;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.08em;
    color: #a1a1aa;
    margin-right: 0.55rem;
}
.st-task-id-value {
    font-family: 'JetBrains Mono', ui-monospace, monospace;
    font-size: 0.86rem;
    font-weight: 650;
    color: #fafaf9;
    word-break: break-all;
}

.st-kpi-card {
    background: linear-gradient(180deg, #16161b 0%, #121216 100%);
    border: 1px solid rgba(255, 255, 255, 0.08);
    border-top: 2px solid var(--accent, #ff5a1f);
    border-radius: 12px;
    padding: 0.88rem 1rem;
    min-height: 114px;
    height: 100%;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    transition: border-color 160ms ease, transform 160ms ease, box-shadow 160ms ease;
    box-shadow: 0 4px 16px rgba(0, 0, 0, 0.28);
}
.st-kpi-card:hover {
    border-color: rgba(255, 90, 31, 0.36);
    transform: translateY(-1px);
    box-shadow: 0 10px 24px rgba(0, 0, 0, 0.42);
}
.st-kpi-label {
    font-size: 0.7rem;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.08em;
    color: #a1a1aa;
}
.st-kpi-value {
    font-size: 1.5rem;
    font-weight: 800;
    color: #fafaf9;
    font-variant-numeric: tabular-nums;
    line-height: 1.24;
    margin: 0.24rem 0;
}
.st-kpi-value--md {
    font-size: 1.12rem;
    font-weight: 700;
    line-height: 1.3;
}
.st-kpi-value--mono {
    font-size: 0.88rem;
    font-weight: 650;
    font-family: 'JetBrains Mono', ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
    overflow-wrap: anywhere;
    line-height: 1.35;
}
.st-kpi-sub {
    font-size: 0.75rem;
    color: #71717a;
    line-height: 1.35;
    overflow-wrap: anywhere;
}

.st-verdict-badge {
    display: inline-flex;
    align-items: center;
    gap: 0.42rem;
    padding: 0.34rem 0.82rem;
    border-radius: 999px;
    font-size: 0.78rem;
    font-weight: 700;
    letter-spacing: 0.04em;
    font-family: 'JetBrains Mono', ui-monospace, monospace;
}

.st-info-card {
    background: #17171c;
    border: 1px solid rgba(255, 255, 255, 0.08);
    border-radius: 10px;
    padding: 0.8rem 0.95rem;
    margin-bottom: 0.62rem;
}
.st-info-card-label {
    font-size: 0.69rem;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.08em;
    color: #ff8a4c;
    margin-bottom: 0.26rem;
}
.st-info-card-body {
    font-size: 0.9rem;
    color: #f4f4f5;
    line-height: 1.48;
    word-break: break-word;
}

div[data-testid="stVerticalBlockBorderWrapper"] {
    background: rgba(18, 18, 22, 0.90);
    border: 1px solid rgba(255, 255, 255, 0.08) !important;
    border-radius: 13px !important;
    box-shadow: 0 8px 28px rgba(0, 0, 0, 0.32);
}

div[data-testid="stMetric"] {
    background: #16161b;
    border: 1px solid rgba(255, 255, 255, 0.08);
    border-radius: 10px;
    padding: 0.7rem 0.9rem;
}
div[data-testid="stMetricLabel"] {
    color: #a1a1aa !important;
    font-size: 0.76rem !important;
}
div[data-testid="stMetricValue"] {
    color: #fafaf9 !important;
    font-variant-numeric: tabular-nums;
}

.stTabs [data-baseweb="tab-list"] {
    gap: 0.45rem;
    background: #111115;
    padding: 0.34rem;
    border-radius: 11px;
    border: 1px solid rgba(255, 255, 255, 0.08);
    margin-bottom: 0.95rem;
}
.stTabs [data-baseweb="tab"] {
    border-radius: 8px;
    padding: 0.54rem 1.08rem;
    font-weight: 600;
    font-size: 0.88rem;
    color: #a1a1aa;
    transition: all 150ms ease;
}
.stTabs [data-baseweb="tab"]:hover {
    color: #fafaf9;
    background: rgba(255, 255, 255, 0.04);
}
.stTabs [aria-selected="true"] {
    background: linear-gradient(90deg, rgba(255, 90, 31, 0.20) 0%, rgba(245, 158, 11, 0.14) 100%) !important;
    color: #fafaf9 !important;
    border: 1px solid rgba(255, 90, 31, 0.44);
    box-shadow: 0 2px 12px rgba(255, 90, 31, 0.18);
}
.stTabs [data-baseweb="tab-highlight"] {
    background-color: #ff5a1f !important;
}

.stButton > button[kind="primary"] {
    background: linear-gradient(95deg, #ff5a1f 0%, #ea580c 60%, #f97316 100%);
    border: 1px solid rgba(255, 154, 98, 0.45);
    color: #ffffff;
    font-weight: 700;
    letter-spacing: 0.01em;
    border-radius: 9px;
    box-shadow: 0 6px 20px rgba(255, 90, 31, 0.30);
    transition: all 150ms ease;
}
.stButton > button[kind="primary"]:hover {
    filter: brightness(1.08);
    transform: translateY(-1px);
    box-shadow: 0 10px 26px rgba(255, 90, 31, 0.40);
}
.stButton > button[kind="secondary"],
.stDownloadButton > button {
    background: #18181d;
    border: 1px solid rgba(255, 255, 255, 0.12);
    color: #f4f4f5;
    font-weight: 600;
    border-radius: 9px;
    transition: all 150ms ease;
}
.stButton > button[kind="secondary"]:hover,
.stDownloadButton > button:hover {
    border-color: rgba(255, 90, 31, 0.55);
    background: #1f1f26;
    color: #ffffff;
}

[data-testid="stFileUploaderDropzone"] {
    background: #16161b !important;
    border: 1.5px dashed rgba(255, 90, 31, 0.38) !important;
    border-radius: 11px !important;
    transition: border-color 150ms ease, background-color 150ms ease;
}
[data-testid="stFileUploaderDropzone"]:hover {
    border-color: rgba(255, 90, 31, 0.72) !important;
    background: rgba(255, 90, 31, 0.05) !important;
}

[data-baseweb="select"] > div,
[data-baseweb="input"] > div,
[data-baseweb="textarea"] > div {
    background-color: #16161b !important;
    border-color: rgba(255, 255, 255, 0.11) !important;
}
[data-baseweb="tag"] {
    background-color: rgba(255, 90, 31, 0.20) !important;
    border: 1px solid rgba(255, 90, 31, 0.45) !important;
    color: #ffd7c2 !important;
}

[data-testid="stExpander"] {
    background: #141418;
    border: 1px solid rgba(255, 255, 255, 0.08);
    border-radius: 10px;
}

@media (max-width: 900px) {
    .block-container {
        padding-left: 0.9rem;
        padding-right: 0.9rem;
    }
    .st-hero {
        padding: 1rem;
    }
}
</style>
"""


def inject_graphite_theme() -> None:
    """Inject the Graphite Black + Electric Orange CSS layer."""
    st.markdown(_CSS, unsafe_allow_html=True)


def render_product_header(
    *,
    configured_model: str,
    evaluated_model: str | None = None,
    api_ok: bool,
) -> None:
    """Render the branded top SaaS command shell."""
    status_pill = (
        '<span class="st-pill st-pill-live"><span class="st-dot-ok"></span>Gemini Ready</span>'
        if api_ok
        else '<span class="st-pill"><span class="st-dot-warn"></span>API Key Missing</span>'
    )
    eval_pill = (
        f'<span class="st-pill st-pill-orange">Evaluated: {html.escape(evaluated_model)}</span>'
        if evaluated_model
        else ""
    )
    st.markdown(
        f"""
        <div class="st-hero">
            <div class="st-hero-left">
                <div class="st-hero-emblem">
                    <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round">
                        <circle cx="11" cy="11" r="7"/>
                        <path d="m21 21-4.3-4.3"/>
                        <path d="M11 8v6M8 11h6"/>
                    </svg>
                </div>
                <div>
                    <div class="st-hero-title-row">
                        <h1 class="st-hero-title">{html.escape(BRAND_NAME)}</h1>
                        <span class="st-hero-version">Visual QA Suite</span>
                    </div>
                    <p class="st-hero-tagline">{html.escape(BRAND_TAGLINE)}</p>
                </div>
            </div>
            <div class="st-hero-badges">
                {status_pill}
                <span class="st-pill">Configured: {html.escape(configured_model)}</span>
                {eval_pill}
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_workflow_pipeline() -> None:
    """Render a compact 4-step workflow strip clarifying synthetic vs real testing paths."""
    st.markdown(
        """
        <div class="st-workflow-shell">
            <div class="st-workflow-steps">
                <span class="st-workflow-step"><span class="st-workflow-num">1</span>Screenshot Input</span>
                <span class="st-workflow-arrow">→</span>
                <span class="st-workflow-step"><span class="st-workflow-num">2</span>Gemini Vision Analysis</span>
                <span class="st-workflow-arrow">→</span>
                <span class="st-workflow-step"><span class="st-workflow-num">3</span>Independent Ground-Truth Verification</span>
                <span class="st-workflow-arrow">→</span>
                <span class="st-workflow-step"><span class="st-workflow-num">4</span>Accuracy &amp; Blind-Spot Report</span>
            </div>
            <p class="st-workflow-note">
                <strong>Testing Studio</strong> renders controlled synthetic Playwright screenshots ·
                <strong>Real Screenshot QA</strong> evaluates user-uploaded real screenshots separately.
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_product_sidebar(
    *,
    configured_model: str,
    evaluated_model: str | None,
    api_ok: bool,
    chromium_ok: bool,
    benchmark_count: int,
    real_upload_count: int,
    real_report_count: int,
) -> None:
    """Render the compact Graphite sidebar with live telemetry and module guide."""
    with st.sidebar:
        st.markdown(
            f"""
            <div class="st-side-brand">
                <div class="st-logo-mark">ST</div>
                <div>
                    <p class="st-side-title">{html.escape(BRAND_NAME)}</p>
                    <p class="st-side-sub">{html.escape(BRAND_TAGLINE)}</p>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        st.markdown('<div class="st-side-group-label">Live Environment</div>', unsafe_allow_html=True)
        api_html = (
            '<span class="st-dot-ok"></span>Ready'
            if api_ok
            else '<span class="st-dot-warn"></span>Missing Key'
        )
        chrome_html = (
            '<span class="st-dot-ok"></span>Ready'
            if chromium_ok
            else '<span class="st-dot-warn"></span>Offline'
        )
        eval_display = evaluated_model or "None yet"
        st.markdown(
            f"""
            <div class="st-side-status-row">
                <span class="st-side-status-key">Configured (.env)</span>
                <span class="st-side-status-val">{html.escape(configured_model)}</span>
            </div>
            <div class="st-side-status-row">
                <span class="st-side-status-key">Evaluated Report</span>
                <span class="st-side-status-val">{html.escape(eval_display)}</span>
            </div>
            <div class="st-side-status-row">
                <span class="st-side-status-key">Gemini · Playwright</span>
                <span class="st-side-status-val">{api_html} · {chrome_html}</span>
            </div>
            """,
            unsafe_allow_html=True,
        )

        st.markdown('<div class="st-side-group-label">Isolated Workspaces</div>', unsafe_allow_html=True)
        st.markdown(
            f"""
            <div class="st-side-status-row">
                <span class="st-side-status-key">Benchmark Suite</span>
                <span class="st-side-status-val">{benchmark_count}/60</span>
            </div>
            <div class="st-side-status-row">
                <span class="st-side-status-key">Real Uploads / Reports</span>
                <span class="st-side-status-val">{real_upload_count} / {real_report_count}</span>
            </div>
            """,
            unsafe_allow_html=True,
        )

        st.markdown('<div class="st-side-group-label">Modules</div>', unsafe_allow_html=True)
        st.markdown(
            """
            <div class="st-side-nav-card">
                <p class="st-side-nav-title">1 · Testing Studio</p>
                <p class="st-side-nav-desc">Playwright synthetic defect screenshots + ground truth.</p>
            </div>
            <div class="st-side-nav-card">
                <p class="st-side-nav-title">2 · Benchmark Dashboard</p>
                <p class="st-side-nav-desc">Gemini Vision accuracy, errors &amp; blind spots.</p>
            </div>
            <div class="st-side-nav-card">
                <p class="st-side-nav-title">3 · Real Screenshot QA</p>
                <p class="st-side-nav-desc">Gemini Vision QA on uploaded real screenshots.</p>
            </div>
            """,
            unsafe_allow_html=True,
        )


def render_section_header(
    title: str,
    subtitle: str | None = None,
    *,
    engine_label: str | None = None,
    engine_desc: str | None = None,
) -> None:
    """Render a consistent section header with an optional technology engine badge."""
    sub_html = f'<p class="st-section-sub">{html.escape(subtitle)}</p>' if subtitle else ""
    engine_badge_html = (
        f'<span class="st-engine-badge">{html.escape(engine_label)}</span>'
        if engine_label
        else ""
    )
    engine_desc_html = (
        f'<p class="st-engine-desc">{html.escape(engine_desc)}</p>'
        if engine_desc
        else ""
    )
    st.markdown(
        (
            '<div class="st-section-head">'
            '<div class="st-section-top">'
            f'<h3 class="st-section-title"><span class="st-section-accent-bar"></span>{html.escape(title)}</h3>'
            f"{engine_badge_html}"
            "</div>"
            f"{sub_html}"
            f"{engine_desc_html}"
            "</div>"
        ),
        unsafe_allow_html=True,
    )


def render_task_id_bar(task_id: str, scope_label: str = "Synthetic Playwright Task") -> None:
    """Render a full-width non-cramped Task ID bar above detail cards."""
    st.markdown(
        f"""
        <div class="st-task-id-bar">
            <div>
                <span class="st-task-id-label">Task ID</span>
                <span class="st-task-id-value">{html.escape(task_id)}</span>
            </div>
            <span class="st-pill st-pill-orange">{html.escape(scope_label)}</span>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_kpi_card(
    label: str,
    value: str,
    subtext: str = "",
    *,
    accent: str = "#ff5a1f",
    size: str = "lg",
) -> None:
    """Render a high-contrast Graphite KPI card."""
    sub_html = f'<div class="st-kpi-sub">{html.escape(subtext)}</div>' if subtext else ""
    value_cls = "st-kpi-value"
    if size == "md":
        value_cls = "st-kpi-value st-kpi-value--md"
    elif size == "mono":
        value_cls = "st-kpi-value st-kpi-value--mono"
    st.markdown(
        f"""
        <div class="st-kpi-card" style="--accent: {html.escape(accent)};">
            <div class="st-kpi-label">{html.escape(label)}</div>
            <div class="{value_cls}">{html.escape(value)}</div>
            {sub_html}
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_info_card(label: str, body: str) -> None:
    """Render a layered charcoal detail card."""
    st.markdown(
        f"""
        <div class="st-info-card">
            <div class="st-info-card-label">{html.escape(label)}</div>
            <div class="st-info-card-body">{html.escape(body)}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def verdict_badge_html(verdict: str, detail: str = "") -> str:
    """Return a styled pill badge for evaluation verdicts."""
    style = VERDICT_STYLES.get(
        verdict,
        {
            "label": verdict,
            "fg": "#e4e4e7",
            "bg": "rgba(161, 161, 170, 0.16)",
            "border": "rgba(255, 255, 255, 0.25)",
        },
    )
    detail_html = (
        f'<span style="font-weight: 500; opacity: 0.9;">{html.escape(detail)}</span>'
        if detail
        else ""
    )
    return (
        f'<span class="st-verdict-badge" '
        f'style="color: {style["fg"]}; background: {style["bg"]}; border: 1px solid {style["border"]};">'
        f'{html.escape(style["label"])}{(" · " + detail_html) if detail_html else ""}'
        f"</span>"
    )


def style_verdict_cell(val: Any) -> str:
    """Apply semantic Graphite-theme colors to verdict cells in Pandas Styler DataFrames."""
    style = VERDICT_STYLES.get(str(val))
    if not style:
        return ""
    return f"color: {style['fg']}; background-color: {style['bg']}; font-weight: 700;"


def style_verdict_dataframe(df: pd.DataFrame, verdict_col: str) -> Any:
    """Style a DataFrame's verdict column when present."""
    if verdict_col in df.columns:
        return df.style.map(style_verdict_cell, subset=[verdict_col])
    return df


def build_accuracy_bar_chart(
    df: pd.DataFrame,
    label_col: str,
    *,
    color: str = "#ff5a1f",
    category_order: list[str] | None = None,
) -> alt.Chart:
    """Create a 0-100% Y-axis Graphite + Electric Orange Altair bar chart."""
    x_encoding = alt.X(
        f"{label_col}:N",
        sort=category_order,
        axis=alt.Axis(
            title=None,
            labelAngle=-14,
            labelLimit=0,
            labelOverlap=False,
            labelColor="#e4e4e7",
            labelFontSize=11,
            domainColor="#3f3f46",
            tickColor="#3f3f46",
        ),
    )
    y_encoding = alt.Y(
        "Accuracy (%):Q",
        scale=alt.Scale(domain=[0, 100], nice=False),
        axis=alt.Axis(
            title="Accuracy (%)",
            values=[0, 25, 50, 75, 100],
            labelColor="#a1a1aa",
            titleColor="#a1a1aa",
            gridColor="rgba(255, 255, 255, 0.08)",
            domainColor="#3f3f46",
            tickColor="#3f3f46",
        ),
    )
    tooltip = [
        alt.Tooltip(f"{label_col}:N", title=label_col),
        alt.Tooltip("Accuracy (%):Q", format=".2f"),
        alt.Tooltip("Correct:Q"),
        alt.Tooltip("Incorrect:Q"),
        alt.Tooltip("Ambiguous:Q"),
        alt.Tooltip("Answered:Q"),
        alt.Tooltip("Total:Q"),
    ]
    bars = (
        alt.Chart(df)
        .mark_bar(color=color, cornerRadiusTopLeft=6, cornerRadiusTopRight=6, size=44)
        .encode(x=x_encoding, y=y_encoding, tooltip=tooltip)
    )
    labels = (
        alt.Chart(df)
        .mark_text(dy=-8, fontSize=11, fontWeight="bold", color="#fafaf9")
        .encode(x=x_encoding, y=y_encoding, text="Accuracy Label:N")
    )
    return (
        (bars + labels)
        .properties(
            height=268,
            background="transparent",
            padding={"top": 22, "left": 8, "right": 8, "bottom": 8},
        )
        .configure_view(stroke=None)
    )
