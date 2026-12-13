"""Unified Design System (UDSE 1.0) styling for Eagles Wing ML."""
from __future__ import annotations

import streamlit as st

UDSE_CSS = """
<style>
:root {
    --ew-navy: #10213A;
    --ew-navy-soft: #1B3358;
    --ew-gold: #B08D4F;
    --ew-gold-dark: #8C6B32;
    --ew-gold-tint: #F4EFE4;
    --ew-canvas: #F7F5F0;
    --ew-surface: #FFFFFF;
    --ew-border: #E5DFD3;
    --ew-border-strong: #D3C9B6;
    --ew-text: #182230;
    --ew-muted: #526071;
    --ew-radius-md: 12px;
    --ew-radius-lg: 16px;
}

/* Main layout container */
.stApp {
    background-color: var(--ew-canvas);
    color: var(--ew-text);
}

.block-container {
    max-width: 1080px;
    padding-top: 1.5rem;
    padding-bottom: 3rem;
    padding-left: 1.5rem;
    padding-right: 1.5rem;
}

/* Hide default Streamlit chrome clutter while keeping accessibility */
#MainMenu {visibility: hidden;}
footer {visibility: hidden;}
header[data-testid="stHeader"] {
    background: transparent;
}

/* Brand Header */
.ew-header-card {
    background-color: var(--ew-navy);
    color: #FFFFFF;
    border-radius: var(--ew-radius-lg);
    padding: 1.5rem 1.75rem;
    border: 1px solid #1E3557;
    margin-bottom: 1.25rem;
}

.ew-brand-kicker {
    display: inline-flex;
    align-items: center;
    gap: 0.45rem;
    font-size: 0.78rem;
    font-weight: 600;
    letter-spacing: 0.08em;
    text-transform: uppercase;
    color: #DFC690;
    margin-bottom: 0.4rem;
}

.ew-brand-title {
    font-size: 1.65rem;
    font-weight: 700;
    line-height: 1.25;
    color: #FFFFFF;
    margin: 0 0 0.4rem 0;
}

.ew-brand-subtitle {
    font-size: 0.95rem;
    line-height: 1.5;
    color: #D5DFEC;
    margin: 0;
    max-width: 68ch;
}

/* Composer Card */
.ew-section-label {
    font-size: 0.8rem;
    font-weight: 600;
    letter-spacing: 0.04em;
    text-transform: uppercase;
    color: var(--ew-muted);
    margin: 0.75rem 0 0.35rem 0;
}

.ew-char-counter {
    font-size: 0.8rem;
    color: var(--ew-muted);
    text-align: right;
    margin-top: -0.35rem;
    margin-bottom: 0.4rem;
}

.ew-char-counter--warn {
    color: #9A5B13;
    font-weight: 600;
}

.ew-char-counter--over {
    color: #B42318;
    font-weight: 700;
}

/* Textarea refinement */
div[data-testid="stTextArea"] textarea {
    background-color: var(--ew-surface);
    border: 1px solid var(--ew-border-strong);
    border-radius: var(--ew-radius-md);
    color: var(--ew-text);
    font-size: 0.96rem;
    line-height: 1.55;
    padding: 0.85rem 1rem;
}

div[data-testid="stTextArea"] textarea:focus {
    border-color: var(--ew-navy);
    box-shadow: 0 0 0 2px rgba(16, 33, 58, 0.12);
}

/* Buttons */
div[data-testid="stButton"] button[kind="primary"] {
    background-color: var(--ew-navy);
    color: #FFFFFF;
    border: 1px solid var(--ew-navy);
    border-radius: 10px;
    font-weight: 600;
    padding: 0.55rem 1.2rem;
}

div[data-testid="stButton"] button[kind="primary"]:hover {
    background-color: var(--ew-navy-soft);
    border-color: var(--ew-navy-soft);
}

div[data-testid="stButton"] button[kind="secondary"] {
    background-color: var(--ew-surface);
    color: var(--ew-navy);
    border: 1px solid var(--ew-border-strong);
    border-radius: 999px;
    font-size: 0.84rem;
    font-weight: 500;
    padding: 0.32rem 0.78rem;
}

div[data-testid="stButton"] button[kind="secondary"]:hover {
    background-color: var(--ew-gold-tint);
    border-color: var(--ew-gold);
    color: var(--ew-navy);
}

/* Recommendation Card */
.ew-card-top {
    background-color: var(--ew-surface);
    border: 1px solid var(--ew-border);
    border-radius: var(--ew-radius-md);
    overflow: hidden;
    margin-bottom: 0.55rem;
}

.ew-thumb-frame {
    position: relative;
    width: 100%;
    aspect-ratio: 16 / 9;
    background-color: var(--ew-navy);
    overflow: hidden;
    display: flex;
    align-items: center;
    justify-content: center;
}

.ew-thumb-img {
    position: relative;
    z-index: 2;
    width: 100%;
    height: 100%;
    object-fit: cover;
    display: block;
}

.ew-thumb-fallback {
    position: absolute;
    inset: 0;
    z-index: 1;
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    gap: 0.25rem;
    width: 100%;
    height: 100%;
    padding: 1rem;
    text-align: center;
    color: #DFC690;
    background-color: var(--ew-navy);
    font-size: 0.82rem;
    font-weight: 600;
}

.ew-rank-badge {
    position: absolute;
    z-index: 3;
    top: 0.6rem;
    left: 0.6rem;
    background-color: rgba(16, 33, 58, 0.92);
    color: #F4E6C6;
    border: 1px solid rgba(223, 198, 144, 0.55);
    border-radius: 999px;
    padding: 0.16rem 0.55rem;
    font-size: 0.75rem;
    font-weight: 700;
    letter-spacing: 0.02em;
}

.ew-card-body {
    padding: 0.9rem 1rem 0.95rem 1rem;
}

.ew-card-title {
    font-size: 0.98rem;
    font-weight: 650;
    line-height: 1.4;
    color: var(--ew-text);
    margin: 0 0 0.45rem 0;
    min-height: 2.8em;
    display: -webkit-box;
    -webkit-line-clamp: 3;
    -webkit-box-orient: vertical;
    overflow: hidden;
}

.ew-card-meta {
    font-size: 0.8rem;
    line-height: 1.4;
    color: var(--ew-muted);
    margin: 0;
}

.ew-card-score-pill {
    display: inline-block;
    margin-top: 0.5rem;
    background-color: var(--ew-gold-tint);
    color: var(--ew-navy);
    border: 1px solid #DFCFAF;
    border-radius: 8px;
    padding: 0.18rem 0.55rem;
    font-size: 0.78rem;
    font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
    font-weight: 600;
}

/* Results summary & Empty state */
.ew-results-header {
    display: flex;
    flex-wrap: wrap;
    align-items: baseline;
    justify-content: space-between;
    gap: 0.5rem;
    margin: 1.15rem 0 0.75rem 0;
    padding-bottom: 0.55rem;
    border-bottom: 1px solid var(--ew-border);
}

.ew-results-title {
    font-size: 1.15rem;
    font-weight: 700;
    color: var(--ew-navy);
    margin: 0;
}

.ew-results-note {
    font-size: 0.83rem;
    color: var(--ew-muted);
    margin: 0;
}

.ew-empty-card {
    background-color: var(--ew-surface);
    border: 1px solid var(--ew-border);
    border-radius: var(--ew-radius-md);
    padding: 1.35rem 1.5rem;
    margin-top: 1rem;
}

.ew-empty-title {
    font-size: 1rem;
    font-weight: 650;
    color: var(--ew-navy);
    margin: 0 0 0.35rem 0;
}

.ew-empty-body {
    font-size: 0.9rem;
    line-height: 1.55;
    color: var(--ew-muted);
    margin: 0;
}

/* Technical Diagnostics Panel */
.ew-diag-card {
    background-color: var(--ew-surface);
    border: 1px solid var(--ew-border-strong);
    border-left: 4px solid var(--ew-gold);
    border-radius: var(--ew-radius-md);
    padding: 1.1rem 1.25rem;
    margin-top: 1.25rem;
}

.ew-diag-header {
    display: flex;
    align-items: center;
    justify-content: space-between;
    flex-wrap: wrap;
    gap: 0.5rem;
    margin-bottom: 0.8rem;
}

.ew-diag-title {
    font-size: 0.98rem;
    font-weight: 700;
    color: var(--ew-navy);
    margin: 0;
}

.ew-status-pill {
    display: inline-block;
    border-radius: 999px;
    padding: 0.16rem 0.65rem;
    font-size: 0.75rem;
    font-weight: 600;
}

.ew-status-pill--ok {
    background-color: #ECFDF3;
    color: #067647;
    border: 1px solid #ABEFC6;
}

.ew-status-pill--warn {
    background-color: #FFFAEB;
    color: #B54708;
    border: 1px solid #FEDF89;
}

.ew-status-pill--err {
    background-color: #FEF3F2;
    color: #B42318;
    border: 1px solid #FECDCA;
}

.ew-diag-grid {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(210px, 1fr));
    gap: 0.7rem 1rem;
}

.ew-diag-item {
    background-color: #FAF9F6;
    border: 1px solid var(--ew-border);
    border-radius: 8px;
    padding: 0.55rem 0.75rem;
}

.ew-diag-key {
    font-size: 0.72rem;
    font-weight: 600;
    text-transform: uppercase;
    letter-spacing: 0.04em;
    color: var(--ew-muted);
    margin-bottom: 0.15rem;
}

.ew-diag-val {
    font-size: 0.84rem;
    font-weight: 600;
    color: var(--ew-text);
    word-break: break-word;
    font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
}

/* Mobile responsiveness */
@media (max-width: 768px) {
    .block-container {
        padding-top: 0.9rem;
        padding-left: 0.85rem;
        padding-right: 0.85rem;
    }

    .ew-header-card {
        padding: 1.15rem 1.15rem;
    }

    .ew-brand-title {
        font-size: 1.35rem;
    }

    .ew-brand-subtitle {
        font-size: 0.88rem;
    }

    .ew-card-title {
        min-height: auto;
    }
}
</style>
"""


def inject_theme() -> None:
    """Inject the Eagles Wing UDSE 1.0 stylesheet into the Streamlit page."""
    st.markdown(UDSE_CSS, unsafe_allow_html=True)
