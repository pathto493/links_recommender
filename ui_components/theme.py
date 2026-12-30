"""Unified Design System (UDSE 1.1 — Midnight Gold Refinement) styling for Eagles Wing ML."""
from __future__ import annotations

import streamlit as st

MIDNIGHT_GOLD_TOKENS: dict[str, str] = {
    "bg": "#0B111C",
    "hero": "#121E30",
    "surface": "#141E2D",
    "surface_secondary": "#1C293B",
    "border": "#2C394C",
    "accent": "#D4B780",
    "accent_hover": "#E0C796",
    "text_primary": "#F3EFE7",
    "text_secondary": "#94A3B8",
    "success": "#60A58A",
    "error": "#E89B9B",
}


def _build_udse_css(tokens: dict[str, str]) -> str:
    return f"""
<style>
:root {{
    --ew-bg: {tokens["bg"]};
    --ew-hero: {tokens["hero"]};
    --ew-surface: {tokens["surface"]};
    --ew-surface-2: {tokens["surface_secondary"]};
    --ew-border: {tokens["border"]};
    --ew-gold: {tokens["accent"]};
    --ew-gold-hover: {tokens["accent_hover"]};
    --ew-gold-subtle: rgba(212, 183, 128, 0.12);
    --ew-gold-border: rgba(212, 183, 128, 0.45);
    --ew-text: {tokens["text_primary"]};
    --ew-muted: {tokens["text_secondary"]};
    --ew-success: {tokens["success"]};
    --ew-success-bg: rgba(96, 165, 138, 0.14);
    --ew-success-border: rgba(96, 165, 138, 0.42);
    --ew-error: {tokens["error"]};
    --ew-error-bg: rgba(232, 155, 155, 0.12);
    --ew-error-border: rgba(232, 155, 155, 0.42);
    --ew-radius-md: 12px;
    --ew-radius-lg: 16px;
}}

/* Base application canvas */
html, body, .stApp, [data-testid="stAppViewContainer"] {{
    background-color: var(--ew-bg);
    color: var(--ew-text);
    overflow-x: hidden;
}}

.block-container {{
    max-width: 1080px;
    padding-top: calc(2.15rem + env(safe-area-inset-top, 0px));
    padding-bottom: calc(2rem + env(safe-area-inset-bottom, 0px));
    padding-left: max(1.15rem, env(safe-area-inset-left, 0px));
    padding-right: max(1.15rem, env(safe-area-inset-right, 0px));
}}

/* Hide default Streamlit chrome clutter while keeping accessibility */
#MainMenu {{visibility: hidden;}}
footer {{visibility: hidden;}}
header[data-testid="stHeader"] {{
    background: transparent;
}}

/* Captions & dividers */
div[data-testid="stCaptionContainer"],
div[data-testid="stCaptionContainer"] p {{
    color: var(--ew-muted);
}}

hr {{
    border-color: var(--ew-border);
    margin: 0.75rem 0;
}}

/* Brand Header */
.ew-header-card {{
    background-color: var(--ew-hero);
    color: var(--ew-text);
    border-radius: var(--ew-radius-lg);
    padding: 1.05rem 1.45rem;
    border: 1px solid var(--ew-border);
    border-top: 2px solid var(--ew-gold);
    margin-bottom: 0.6rem;
}}

.ew-header-top-row {{
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 0.5rem;
}}

.ew-mode-pill {{
    display: inline-block;
    background-color: var(--ew-gold-subtle);
    color: var(--ew-gold);
    border: 1px solid var(--ew-gold-border);
    border-radius: 999px;
    padding: 0.1rem 0.55rem;
    font-size: 0.72rem;
    font-weight: 700;
    letter-spacing: 0.04em;
    text-transform: uppercase;
}}

.ew-brand-mobile-note {{
    display: none;
    font-size: 0.78rem;
    line-height: 1.35;
    color: var(--ew-muted);
    margin: 0.18rem 0 0 0;
}}

.ew-brand-kicker {{
    display: inline-flex;
    align-items: center;
    gap: 0.45rem;
    font-size: 0.76rem;
    font-weight: 600;
    letter-spacing: 0.09em;
    text-transform: uppercase;
    color: var(--ew-gold);
    margin-bottom: 0.3rem;
}}

.ew-brand-title {{
    font-size: 1.55rem;
    font-weight: 700;
    line-height: 1.24;
    color: var(--ew-text);
    margin: 0 0 0.35rem 0;
}}

.ew-brand-subtitle {{
    font-size: 0.93rem;
    line-height: 1.5;
    color: var(--ew-muted);
    margin: 0;
    max-width: 68ch;
}}

/* Composer elevated container */
div[data-testid="stVerticalBlockBorderWrapper"] {{
    background-color: var(--ew-surface);
    border: 1px solid var(--ew-border) !important;
    border-radius: var(--ew-radius-lg) !important;
    padding: 0.2rem 0.25rem;
}}

.ew-section-label {{
    font-size: 0.78rem;
    font-weight: 600;
    letter-spacing: 0.05em;
    text-transform: uppercase;
    color: var(--ew-muted);
    margin: 0.45rem 0 0.3rem 0;
}}

.ew-char-counter {{
    font-size: 0.8rem;
    color: var(--ew-muted);
    text-align: right;
    margin-top: -0.3rem;
    margin-bottom: 0.25rem;
}}

.ew-char-counter--warn {{
    color: var(--ew-gold);
    font-weight: 600;
}}

.ew-char-counter--over {{
    color: var(--ew-error);
    font-weight: 700;
}}

/* Textarea refinement */
div[data-testid="stTextArea"] label,
div[data-testid="stTextArea"] label p {{
    color: var(--ew-text);
    font-weight: 600;
    font-size: 0.95rem;
}}

div[data-testid="stTextArea"] div[data-baseweb="textarea"],
div[data-testid="stTextArea"] div[data-baseweb="base-input"] {{
    background-color: var(--ew-surface-2);
    border-color: var(--ew-border);
    border-radius: var(--ew-radius-md);
}}

div[data-testid="stTextArea"] textarea {{
    background-color: var(--ew-surface-2);
    border: 1px solid var(--ew-border);
    border-radius: var(--ew-radius-md);
    color: var(--ew-text);
    caret-color: var(--ew-gold);
    font-size: 0.96rem;
    line-height: 1.55;
    padding: 0.8rem 0.95rem;
}}

div[data-testid="stTextArea"] textarea::placeholder {{
    color: var(--ew-muted);
    opacity: 0.9;
}}

div[data-testid="stTextArea"] textarea:focus,
div[data-testid="stTextArea"] textarea:focus-visible {{
    border-color: var(--ew-gold);
    outline: 2px solid var(--ew-gold);
    outline-offset: 1px;
    box-shadow: none;
}}

/* Primary & Secondary Buttons */
div[data-testid="stButton"] button[kind="primary"] {{
    background-color: var(--ew-gold);
    color: var(--ew-bg);
    border: 1px solid var(--ew-gold);
    border-radius: 10px;
    font-weight: 650;
    padding: 0.5rem 1.15rem;
}}

div[data-testid="stButton"] button[kind="primary"] p {{
    color: var(--ew-bg);
    font-weight: 650;
}}

div[data-testid="stButton"] button[kind="primary"]:hover:not(:disabled) {{
    background-color: var(--ew-gold-hover);
    border-color: var(--ew-gold-hover);
    color: var(--ew-bg);
}}

div[data-testid="stButton"] button[kind="primary"]:focus-visible {{
    outline: 2px solid var(--ew-text);
    outline-offset: 2px;
}}

div[data-testid="stButton"] button[kind="primary"]:disabled {{
    background-color: var(--ew-surface-2);
    color: var(--ew-muted);
    border: 1px solid var(--ew-border);
    opacity: 0.72;
}}

div[data-testid="stButton"] button[kind="primary"]:disabled p {{
    color: var(--ew-muted);
}}

/* Topic chips & secondary buttons */
div[data-testid="stButton"] button[kind="secondary"] {{
    background-color: var(--ew-surface-2);
    color: var(--ew-text);
    border: 1px solid var(--ew-border);
    border-radius: 999px;
    font-size: 0.83rem;
    font-weight: 500;
    padding: 0.3rem 0.72rem;
}}

div[data-testid="stButton"] button[kind="secondary"] p {{
    color: inherit;
}}

div[data-testid="stButton"] button[kind="secondary"]:hover:not(:disabled) {{
    background-color: var(--ew-gold-subtle);
    border-color: var(--ew-gold);
    color: var(--ew-gold);
}}

div[data-testid="stButton"] button[kind="secondary"]:focus-visible {{
    outline: 2px solid var(--ew-gold);
    outline-offset: 2px;
}}

div[data-testid="stButton"] button[kind="secondary"]:disabled {{
    background-color: transparent;
    color: var(--ew-muted);
    border-color: var(--ew-border);
    opacity: 0.5;
}}

/* Subtle outlined Clear button */
.st-key-clear_reflection_btn button {{
    background-color: transparent !important;
    color: var(--ew-text) !important;
    border: 1px solid var(--ew-border) !important;
    border-radius: 10px !important;
    font-weight: 500 !important;
    padding: 0.5rem 0.9rem !important;
}}

.st-key-clear_reflection_btn button:hover:not(:disabled) {{
    background-color: var(--ew-gold-subtle) !important;
    border-color: var(--ew-gold) !important;
    color: var(--ew-gold) !important;
}}

.st-key-clear_reflection_btn button:disabled {{
    color: var(--ew-muted) !important;
    opacity: 0.45 !important;
}}

/* Segmented controls (View mode & Suggestion presets) */
div[data-testid="stButtonGroup"] button {{
    background-color: var(--ew-surface-2);
    color: var(--ew-text);
    border: 1px solid var(--ew-border);
    font-size: 0.84rem;
    font-weight: 500;
}}

div[data-testid="stButtonGroup"] button:hover {{
    border-color: var(--ew-gold);
    color: var(--ew-gold);
    background-color: var(--ew-gold-subtle);
}}

div[data-testid="stButtonGroup"] button[aria-pressed="true"],
div[data-testid="stButtonGroup"] button[kind="segmented_controlActive"],
div[data-testid="stButtonGroup"] button[kind="pillsActive"] {{
    background-color: var(--ew-gold);
    color: var(--ew-bg);
    border-color: var(--ew-gold);
    font-weight: 650;
}}

div[data-testid="stButtonGroup"] button[aria-pressed="true"] p,
div[data-testid="stButtonGroup"] button[kind="segmented_controlActive"] p,
div[data-testid="stButtonGroup"] button[kind="pillsActive"] p {{
    color: var(--ew-bg);
    font-weight: 650;
}}

div[data-testid="stButtonGroup"] button:focus-visible {{
    outline: 2px solid var(--ew-gold);
    outline-offset: 2px;
}}

/* Expander (Example reflections) */
div[data-testid="stExpander"] {{
    background-color: var(--ew-surface-2);
    border: 1px solid var(--ew-border);
    border-radius: var(--ew-radius-md);
}}

div[data-testid="stExpander"] details {{
    background-color: var(--ew-surface-2);
    border-radius: var(--ew-radius-md);
}}

div[data-testid="stExpander"] summary {{
    color: var(--ew-text);
    font-weight: 500;
}}

div[data-testid="stExpander"] summary:hover {{
    color: var(--ew-gold);
}}

div[data-testid="stExpander"] summary:focus-visible {{
    outline: 2px solid var(--ew-gold);
    outline-offset: 2px;
    border-radius: var(--ew-radius-md);
}}

/* Watch on YouTube Link Button (Champagne Gold) */
div[data-testid="stLinkButton"] a {{
    background-color: var(--ew-gold);
    color: var(--ew-bg) !important;
    border: 1px solid var(--ew-gold);
    border-radius: 10px;
    font-weight: 650;
    text-decoration: none;
}}

div[data-testid="stLinkButton"] a p {{
    color: var(--ew-bg) !important;
    font-weight: 650;
}}

div[data-testid="stLinkButton"] a:hover {{
    background-color: var(--ew-gold-hover);
    border-color: var(--ew-gold-hover);
    color: var(--ew-bg) !important;
}}

div[data-testid="stLinkButton"] a:focus-visible {{
    outline: 2px solid var(--ew-text);
    outline-offset: 2px;
}}

/* Share Popover Button & Body */
div[data-testid="stPopover"] button {{
    background-color: var(--ew-surface-2);
    color: var(--ew-text);
    border: 1px solid var(--ew-border);
    border-radius: 10px;
    font-weight: 500;
}}

div[data-testid="stPopover"] button:hover {{
    border-color: var(--ew-gold);
    color: var(--ew-gold);
    background-color: var(--ew-gold-subtle);
}}

div[data-testid="stPopover"] button:focus-visible {{
    outline: 2px solid var(--ew-gold);
    outline-offset: 2px;
}}

div[data-testid="stPopoverBody"] {{
    background-color: var(--ew-surface);
    border: 1px solid var(--ew-border);
    color: var(--ew-text);
    border-radius: var(--ew-radius-md);
}}

/* Code blocks (Share URL & diagnostic snippets) */
div[data-testid="stCode"],
div[data-testid="stCode"] pre {{
    background-color: var(--ew-bg);
    border: 1px solid var(--ew-border);
    border-radius: 8px;
    color: var(--ew-text);
}}

/* Alerts (Error & Warning) */
div[data-testid="stAlert"] {{
    background-color: var(--ew-surface-2);
    border: 1px solid var(--ew-border);
    border-radius: var(--ew-radius-md);
    color: var(--ew-text);
}}

div[data-testid="stAlert"][data-baseweb="notification"] {{
    background-color: var(--ew-surface-2);
    color: var(--ew-text);
}}

/* Spinner */
div[data-testid="stSpinner"] {{
    color: var(--ew-muted);
}}

/* Recommendation Card */
.ew-card-top {{
    background-color: var(--ew-surface);
    border: 1px solid var(--ew-border);
    border-radius: var(--ew-radius-md);
    overflow: hidden;
    margin-bottom: 0.45rem;
}}

.ew-thumb-frame {{
    position: relative;
    width: 100%;
    aspect-ratio: 16 / 9;
    background-color: var(--ew-hero);
    border-bottom: 1px solid var(--ew-border);
    overflow: hidden;
    display: flex;
    align-items: center;
    justify-content: center;
}}

.ew-thumb-img {{
    position: relative;
    z-index: 2;
    width: 100%;
    height: 100%;
    object-fit: cover;
    display: block;
}}

.ew-thumb-fallback {{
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
    color: var(--ew-gold);
    background-color: var(--ew-hero);
    font-size: 0.82rem;
    font-weight: 600;
}}

.ew-thumb-fallback-sub {{
    font-weight: 400;
    color: var(--ew-muted);
}}

.ew-rank-badge {{
    position: absolute;
    z-index: 3;
    top: 0.55rem;
    left: 0.55rem;
    background-color: rgba(11, 17, 28, 0.92);
    color: var(--ew-gold);
    border: 1px solid var(--ew-gold-border);
    border-radius: 999px;
    padding: 0.14rem 0.55rem;
    font-size: 0.75rem;
    font-weight: 700;
    letter-spacing: 0.02em;
}}

.ew-card-body {{
    padding: 0.85rem 0.95rem 0.9rem 0.95rem;
}}

.ew-card-title {{
    font-size: 0.97rem;
    font-weight: 650;
    line-height: 1.4;
    color: var(--ew-text);
    margin: 0 0 0.4rem 0;
    min-height: 2.8em;
    display: -webkit-box;
    -webkit-line-clamp: 3;
    -webkit-box-orient: vertical;
    overflow: hidden;
}}

.ew-card-meta {{
    font-size: 0.8rem;
    line-height: 1.4;
    color: var(--ew-muted);
    margin: 0;
}}

.ew-card-score-pill {{
    display: inline-block;
    margin-top: 0.45rem;
    background-color: var(--ew-gold-subtle);
    color: var(--ew-gold);
    border: 1px solid var(--ew-gold-border);
    border-radius: 8px;
    padding: 0.18rem 0.55rem;
    font-size: 0.78rem;
    font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
    font-weight: 600;
}}

/* Results summary & Empty state */
.ew-results-header {{
    display: flex;
    flex-wrap: wrap;
    align-items: baseline;
    justify-content: space-between;
    gap: 0.5rem;
    margin: 0.9rem 0 0.65rem 0;
    padding-bottom: 0.5rem;
    border-bottom: 1px solid var(--ew-border);
}}

.ew-results-title {{
    font-size: 1.12rem;
    font-weight: 700;
    color: var(--ew-text);
    margin: 0;
}}

.ew-results-note {{
    font-size: 0.82rem;
    color: var(--ew-muted);
    margin: 0;
}}

.ew-empty-card {{
    background-color: var(--ew-surface);
    border: 1px solid var(--ew-border);
    border-radius: var(--ew-radius-md);
    padding: 1.15rem 1.35rem;
    margin-top: 0.75rem;
}}

.ew-empty-title {{
    font-size: 1rem;
    font-weight: 650;
    color: var(--ew-text);
    margin: 0 0 0.3rem 0;
}}

.ew-empty-body {{
    font-size: 0.9rem;
    line-height: 1.55;
    color: var(--ew-muted);
    margin: 0;
}}

/* Technical Diagnostics Panel */
.ew-diag-card {{
    background-color: var(--ew-surface);
    border: 1px solid var(--ew-border);
    border-left: 3px solid var(--ew-gold);
    border-radius: var(--ew-radius-md);
    padding: 1rem 1.2rem;
    margin-top: 1rem;
}}

.ew-diag-header {{
    display: flex;
    align-items: center;
    justify-content: space-between;
    flex-wrap: wrap;
    gap: 0.5rem;
    margin-bottom: 0.75rem;
}}

.ew-diag-title {{
    font-size: 0.98rem;
    font-weight: 700;
    color: var(--ew-text);
    margin: 0;
}}

.ew-status-pill {{
    display: inline-block;
    border-radius: 999px;
    padding: 0.16rem 0.65rem;
    font-size: 0.75rem;
    font-weight: 600;
}}

.ew-status-pill--ok {{
    background-color: var(--ew-success-bg);
    color: var(--ew-success);
    border: 1px solid var(--ew-success-border);
}}

.ew-status-pill--warn {{
    background-color: var(--ew-gold-subtle);
    color: var(--ew-gold);
    border: 1px solid var(--ew-gold-border);
}}

.ew-status-pill--err {{
    background-color: var(--ew-error-bg);
    color: var(--ew-error);
    border: 1px solid var(--ew-error-border);
}}

.ew-diag-error {{
    color: var(--ew-error);
    background-color: var(--ew-error-bg);
    border: 1px solid var(--ew-error-border);
    border-radius: 8px;
    padding: 0.5rem 0.75rem;
    font-size: 0.84rem;
    margin: 0 0 0.75rem 0;
}}

.ew-diag-grid {{
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(210px, 1fr));
    gap: 0.6rem 0.85rem;
}}

.ew-diag-item {{
    background-color: var(--ew-surface-2);
    border: 1px solid var(--ew-border);
    border-radius: 8px;
    padding: 0.5rem 0.7rem;
}}

.ew-diag-key {{
    font-size: 0.72rem;
    font-weight: 600;
    text-transform: uppercase;
    letter-spacing: 0.04em;
    color: var(--ew-muted);
    margin-bottom: 0.15rem;
}}

.ew-diag-val {{
    font-size: 0.84rem;
    font-weight: 600;
    color: var(--ew-text);
    word-break: break-word;
    font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
}}

/* Mobile responsiveness */
/* EYPI 1.0 — Embedded YouTube Playback & Watch by Link */
.st-key-eypi_now_playing_panel {{
    background-color: var(--ew-surface);
    border: 1px solid var(--ew-border);
    border-top: 2px solid var(--ew-gold);
    border-radius: var(--ew-radius-lg);
    margin: 0.85rem 0 0.95rem 0;
}}

.ew-player-header {{
    margin-bottom: 0.35rem;
}}

.ew-player-eyebrow {{
    font-size: 0.74rem;
    font-weight: 700;
    letter-spacing: 0.09em;
    text-transform: uppercase;
    color: var(--ew-gold);
    margin-bottom: 0.2rem;
}}

.ew-player-title {{
    font-size: 1.16rem;
    font-weight: 700;
    line-height: 1.32;
    color: var(--ew-text);
    margin: 0 0 0.25rem 0;
    overflow-wrap: anywhere;
}}

.ew-player-meta {{
    font-size: 0.83rem;
    line-height: 1.45;
    color: var(--ew-muted);
    margin: 0;
}}

.st-key-eypi_video_frame {{
    max-width: 820px;
    margin: 0.35rem auto 0.65rem auto;
}}

.st-key-eypi_video_frame iframe,
.st-key-eypi_video_frame video {{
    border-radius: var(--ew-radius-md);
    width: 100% !important;
    max-width: 100%;
    height: 410px !important;
}}

.ew-player-fallback-note {{
    font-size: 0.79rem;
    line-height: 1.45;
    color: var(--ew-muted);
    margin: 0.45rem 0 0 0;
}}

/* Subtle outlined player Close & Clear Link controls */
.st-key-eypi_close_player_btn button,
.st-key-eypi_clear_link_btn button,
.st-key-eypi_prev_btn button,
.st-key-eypi_next_btn button {{
    border-radius: 10px !important;
    font-weight: 550 !important;
    padding: 0.45rem 0.85rem !important;
}}

.st-key-eypi_close_player_btn button,
.st-key-eypi_clear_link_btn button {{
    background-color: transparent !important;
    color: var(--ew-text) !important;
    border: 1px solid var(--ew-border) !important;
}}

.st-key-eypi_close_player_btn button:hover:not(:disabled),
.st-key-eypi_clear_link_btn button:hover:not(:disabled) {{
    background-color: var(--ew-gold-subtle) !important;
    border-color: var(--ew-gold) !important;
    color: var(--ew-gold) !important;
}}

/* Secondary styling for Open on YouTube links inside cards & player */
.st-key-eypi_cards_grid div[data-testid="stLinkButton"] a,
.st-key-eypi_player_ext_link div[data-testid="stLinkButton"] a {{
    background-color: transparent !important;
    color: var(--ew-text) !important;
    border: 1px solid var(--ew-border) !important;
    font-weight: 500 !important;
    font-size: 0.85rem !important;
}}

.st-key-eypi_cards_grid div[data-testid="stLinkButton"] a p,
.st-key-eypi_player_ext_link div[data-testid="stLinkButton"] a p {{
    color: inherit !important;
    font-weight: 500 !important;
}}

.st-key-eypi_cards_grid div[data-testid="stLinkButton"] a:hover,
.st-key-eypi_player_ext_link div[data-testid="stLinkButton"] a:hover {{
    background-color: var(--ew-gold-subtle) !important;
    border-color: var(--ew-gold) !important;
    color: var(--ew-gold) !important;
}}

/* Selected Recommendation Card Highlight */
.ew-card-top--selected {{
    border: 2px solid var(--ew-gold);
    background-color: var(--ew-surface-2);
}}

.ew-selected-badge {{
    position: absolute;
    z-index: 3;
    top: 0.55rem;
    right: 0.55rem;
    background-color: var(--ew-gold);
    color: var(--ew-bg);
    border-radius: 999px;
    padding: 0.14rem 0.6rem;
    font-size: 0.74rem;
    font-weight: 700;
    letter-spacing: 0.02em;
}}

.ew-selected-row {{
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    justify-content: space-between;
    gap: 0.35rem;
    margin-bottom: 0.4rem;
}}

.ew-selected-text {{
    font-size: 0.75rem;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.05em;
    color: var(--ew-gold);
}}

.ew-jump-link {{
    font-size: 0.78rem;
    font-weight: 600;
    color: var(--ew-gold) !important;
    text-decoration: underline;
    text-underline-offset: 2px;
}}

.ew-jump-link:hover {{
    color: var(--ew-gold-hover) !important;
}}

/* Watch by Link panel & text input */
.ew-link-header {{
    margin-bottom: 0.35rem;
}}

.ew-link-heading {{
    font-size: 1.15rem;
    font-weight: 700;
    color: var(--ew-text);
    margin: 0 0 0.2rem 0;
}}

.ew-link-subtitle {{
    font-size: 0.9rem;
    color: var(--ew-muted);
    margin: 0;
}}

div[data-testid="stTextInput"] label,
div[data-testid="stTextInput"] label p {{
    color: var(--ew-text);
    font-weight: 600;
    font-size: 0.92rem;
}}

div[data-testid="stTextInput"] input {{
    background-color: var(--ew-surface-2);
    border: 1px solid var(--ew-border);
    border-radius: var(--ew-radius-md);
    color: var(--ew-text);
    caret-color: var(--ew-gold);
    font-size: 0.94rem;
}}

div[data-testid="stTextInput"] input:focus,
div[data-testid="stTextInput"] input:focus-visible {{
    border-color: var(--ew-gold);
    outline: 2px solid var(--ew-gold);
    outline-offset: 1px;
    box-shadow: none;
}}

/* MFVDEX 1.1 & MVPUIR 1.1.1 — Compact Search Summary, Non-Overlapping Rows & Video Modal */
.ew-summary-text {{
    min-width: 0;
}}

.ew-summary-title {{
    font-size: 1.02rem;
    font-weight: 700;
    line-height: 1.28;
    color: var(--ew-text);
    margin: 0;
}}

.ew-summary-note {{
    font-size: 0.78rem;
    line-height: 1.3;
    color: var(--ew-muted);
    margin: 0.12rem 0 0 0;
}}

.st-key-mfvdex_search_summary {{
    margin-bottom: 0.4rem;
}}

.st-key-mfvdex_topics_toggle_btn button {{
    color: var(--ew-gold) !important;
    font-size: 0.83rem !important;
    font-weight: 600 !important;
    padding: 0.25rem 0.55rem !important;
}}

/* Recommendation preview: vertical card on desktop (>768px), horizontal non-overlapping row on mobile */
.ew-rec-preview {{
    display: flex;
    flex-direction: column;
    gap: 0.55rem;
    width: 100%;
    min-width: 0;
}}

.ew-rec-thumb {{
    position: relative;
    width: 100%;
    aspect-ratio: 16 / 9;
    background-color: var(--ew-hero);
    border: 1px solid var(--ew-border);
    border-radius: 10px;
    overflow: hidden;
    display: flex;
    align-items: center;
    justify-content: center;
    flex-shrink: 0;
}}

.ew-rec-preview--selected .ew-rec-thumb {{
    border: 2px solid var(--ew-gold);
}}

.ew-rec-info {{
    flex: 1;
    min-width: 0;
    display: flex;
    flex-direction: column;
    gap: 0.22rem;
}}

.ew-rec-title {{
    font-size: 0.96rem;
    font-weight: 650;
    line-height: 1.36;
    color: var(--ew-text);
    margin: 0;
    display: -webkit-box;
    -webkit-line-clamp: 3;
    -webkit-box-orient: vertical;
    overflow: hidden;
    overflow-wrap: break-word;
    word-break: normal;
}}

.ew-rec-sub {{
    font-size: 0.78rem;
    line-height: 1.3;
    color: var(--ew-muted);
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
}}

.ew-inline-status {{
    display: inline-block;
    align-self: flex-start;
    border-radius: 999px;
    padding: 0.08rem 0.48rem;
    font-size: 0.69rem;
    font-weight: 700;
    letter-spacing: 0.02em;
}}

.ew-inline-status--selected {{
    background-color: var(--ew-gold);
    color: var(--ew-bg);
}}

.ew-inline-status--last {{
    background-color: var(--ew-gold-subtle);
    color: var(--ew-gold);
    border: 1px solid var(--ew-gold-border);
}}

/* Tight card internal spacing */
[class*="st-key-mfvdex_rec_card_"] {{
    padding: 0.55rem 0.65rem !important;
    border-radius: var(--ew-radius-md) !important;
}}

[class*="st-key-mfvdex_rec_card_"] div[data-testid="stVerticalBlock"] {{
    gap: 0.45rem !important;
}}

[class*="st-key-mfvdex_more_"] button {{
    min-width: 44px !important;
    min-height: 40px !important;
    padding: 0.2rem 0.55rem !important;
}}

.ew-watch-position {{
    font-size: 0.86rem;
    font-weight: 700;
    color: var(--ew-gold);
    white-space: nowrap;
    text-align: center;
    padding: 0 0.45rem;
}}

/* Scoped Midnight Gold Dialog Styling (st.dialog) */
div[data-testid="stDialog"] div[role="dialog"] {{
    background-color: var(--ew-surface);
    border: 1px solid var(--ew-border);
    border-top: 2px solid var(--ew-gold);
    border-radius: var(--ew-radius-lg);
    color: var(--ew-text);
    max-height: 90dvh;
    overflow-y: auto;
}}

div[data-testid="stDialog"] div[data-testid="stLinkButton"] a {{
    background-color: transparent !important;
    color: var(--ew-text) !important;
    border: 1px solid var(--ew-border) !important;
    font-weight: 500 !important;
    font-size: 0.85rem !important;
}}

div[data-testid="stDialog"] div[data-testid="stLinkButton"] a p {{
    color: inherit !important;
    font-weight: 500 !important;
}}

div[data-testid="stDialog"] div[data-testid="stLinkButton"] a:hover {{
    background-color: var(--ew-gold-subtle) !important;
    border-color: var(--ew-gold) !important;
    color: var(--ew-gold) !important;
}}

/* Tablet intermediate 2-column layout */
@media (min-width: 641px) and (max-width: 960px) {{
    .st-key-eypi_cards_grid div[data-testid="stHorizontalBlock"] {{
        flex-wrap: wrap !important;
    }}
    .st-key-eypi_cards_grid div[data-testid="stHorizontalBlock"] > div[data-testid="stColumn"] {{
        flex: 1 1 calc(50% - 0.75rem) !important;
        min-width: calc(50% - 0.75rem) !important;
    }}
}}

@media (max-width: 768px) {{
    .block-container {{
        padding-top: calc(1.95rem + env(safe-area-inset-top, 0px));
        padding-bottom: calc(1.5rem + env(safe-area-inset-bottom, 0px));
        padding-left: max(0.8rem, env(safe-area-inset-left, 0px));
        padding-right: max(0.8rem, env(safe-area-inset-right, 0px));
    }}

    .ew-header-card {{
        padding: 0.45rem 0.75rem;
        margin-bottom: 0.35rem;
        border-radius: var(--ew-radius-md);
    }}

    .ew-brand-kicker {{
        margin-bottom: 0;
        font-size: 0.74rem;
    }}

    .ew-brand-title,
    .ew-brand-subtitle {{
        display: none;
    }}

    div[data-testid="stTextArea"] textarea {{
        min-height: 76px !important;
        font-size: 0.96rem;
        padding: 0.6rem 0.75rem;
    }}

    /* Tight vertical list spacing on mobile */
    .st-key-eypi_cards_grid div[data-testid="stVerticalBlock"] {{
        gap: 0.5rem !important;
    }}

    [class*="st-key-mfvdex_rec_card_"] {{
        padding: 0.48rem 0.55rem !important;
    }}

    [class*="st-key-mfvdex_rec_card_"] div[data-testid="stVerticalBlock"] {{
        gap: 0.38rem !important;
    }}

    /* Non-overlapping horizontal mobile row: 96x60 thumb left + wrapping title right */
    .ew-rec-preview {{
        flex-direction: row;
        align-items: flex-start;
        gap: 0.7rem;
    }}

    .ew-rec-thumb {{
        width: 96px;
        height: 60px;
        aspect-ratio: auto;
        border-radius: 8px;
    }}

    .ew-rec-thumb .ew-rank-badge {{
        top: 0.2rem;
        left: 0.2rem;
        padding: 0.05rem 0.36rem;
        font-size: 0.68rem;
    }}

    .ew-rec-title {{
        font-size: 0.92rem;
        line-height: 1.32;
        -webkit-line-clamp: 3;
    }}

    /* Mobile modal sizing */
    div[data-testid="stDialog"] div[role="dialog"] {{
        width: 95vw !important;
        max-width: 95vw !important;
        max-height: 90dvh !important;
        margin: 0.5rem auto !important;
    }}

    .ew-card-title {{
        min-height: auto;
    }}

    .ew-player-title {{
        font-size: 1.02rem;
    }}

    .st-key-eypi_video_frame {{
        max-width: 100%;
    }}

    .st-key-eypi_video_frame iframe,
    .st-key-eypi_video_frame video {{
        height: 250px !important;
    }}

    div[data-testid="stDialog"] button,
    div[data-testid="stDialog"] a,
    .st-key-eypi_now_playing_panel button,
    .st-key-eypi_now_playing_panel a,
    .st-key-eypi_watch_by_link_panel button,
    .st-key-mfvdex_search_summary button,
    .st-key-mfvdex_topbar button,
    [class*="st-key-eypi_watch_btn_"] button,
    [class*="st-key-mfvdex_more_"] button {{
        min-height: 44px;
    }}

    .st-key-mfvdex_topic_chips button {{
        min-height: 40px;
        padding: 0.25rem 0.7rem;
    }}

    .ew-diag-grid {{
        grid-template-columns: 1fr;
    }}
}}
</style>
"""


UDSE_CSS: str = _build_udse_css(MIDNIGHT_GOLD_TOKENS)


def inject_theme() -> None:
    """Inject the Eagles Wing UDSE 1.1 Midnight Gold stylesheet into the Streamlit page."""
    st.markdown(UDSE_CSS, unsafe_allow_html=True)
