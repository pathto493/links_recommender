"""Empty, success-header, and error states for the discovery experience."""
from __future__ import annotations

import html
from typing import Any

import streamlit as st


def render_empty_state() -> None:
    """Render a welcoming initial state before the user submits a reflection."""
    st.markdown(
        """
        <div class="ew-empty-card">
            <h2 class="ew-empty-title">Ready when you are</h2>
            <p class="ew-empty-body">
                Type a short reflection above, or select a topic chip to get started.
                Eagles Wing compares your words against indexed video titles using multilingual
                semantic embeddings to surface messages that relate to your reflection.
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_results_header(count: int, match_basis: str | None = None) -> None:
    """Render a compact summary header above recommendation cards."""
    noun = "recommendation" if count == 1 else "recommendations"
    basis = html.escape(match_basis or "video titles only")
    st.markdown(
        f"""
        <div class="ew-results-header">
            <h2 class="ew-results-title">Top {count} {noun}</h2>
            <p class="ew-results-note">Match basis: {basis} &bull; Transcripts are not indexed</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_error_state(message: str, detail: str | None = None) -> None:
    """Render a clear, non-sensitive error alert."""
    st.error(message)
    if detail:
        st.caption(detail)
