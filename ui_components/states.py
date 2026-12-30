"""Empty, collapsed search summary, success-header, and error states."""
from __future__ import annotations

import html
from typing import Callable

import streamlit as st


def render_empty_state(has_submitted: bool = False, on_edit: Callable[[], None] | None = None) -> None:
    """Render a welcoming initial state or an empty-results state with revise action."""
    if has_submitted:
        st.markdown(
            """
            <div class="ew-empty-card">
                <h2 class="ew-empty-title">No matching messages found</h2>
                <p class="ew-empty-body">
                    Try adjusting a few words in your reflection or picking a topic chip to search again.
                    Eagles Wing matches against indexed video titles only.
                </p>
            </div>
            """,
            unsafe_allow_html=True,
        )
        if on_edit is not None:
            st.button(
                "Edit search",
                key="mfvdex_empty_edit_btn",
                type="primary",
                on_click=on_edit,
            )
        return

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


def format_search_summary_heading(count: int, submitted_topic: str | None = None) -> str:
    """Return a privacy-safe summary heading for the collapsed search bar.

    Never echoes arbitrary free-text reflections.
    """
    noun = "message" if count == 1 else "messages"
    if submitted_topic:
        return f"{count} {noun} on {submitted_topic}"
    return f"{count} {noun} found"


def render_collapsed_search_summary(
    count: int,
    submitted_topic: str | None,
    match_basis: str | None,
    on_edit_search: Callable[[], None],
    on_clear: Callable[[], None],
    last_browsed_rank: int | None = None,
    on_resume_last: Callable[[], None] | None = None,
) -> None:
    """Render the compact collapsed search summary above results."""
    heading = html.escape(format_search_summary_heading(count, submitted_topic))
    basis = html.escape(match_basis or "video titles only")

    with st.container(border=True, key="mfvdex_search_summary"):
        with st.container(
            horizontal=True,
            wrap=True,
            vertical_alignment="center",
            horizontal_alignment="distribute",
            gap="small",
            key="mfvdex_search_summary_row",
        ):
            st.markdown(
                f"""
                <div class="ew-summary-text">
                    <h2 class="ew-summary-title">{heading}</h2>
                    <p class="ew-summary-note">Matched by video title ({basis}) &bull; Tap a message to watch</p>
                </div>
                """,
                unsafe_allow_html=True,
            )
            with st.container(
                horizontal=True,
                wrap=False,
                vertical_alignment="center",
                gap="small",
                key="mfvdex_summary_actions",
            ):
                if last_browsed_rank is not None and on_resume_last is not None:
                    st.button(
                        f"Resume #{last_browsed_rank}",
                        key="mfvdex_resume_last_btn",
                        width="content",
                        on_click=on_resume_last,
                    )
                st.button(
                    "Edit search",
                    key="mfvdex_edit_search_btn",
                    width="content",
                    on_click=on_edit_search,
                )
                st.button(
                    "Clear",
                    key="clear_reflection_btn",
                    width="content",
                    on_click=on_clear,
                )


def render_results_header(count: int, match_basis: str | None = None) -> None:
    """Render a compact summary header above recommendation cards (preserved helper)."""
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


def render_error_state(
    message: str,
    detail: str | None = None,
    on_edit: Callable[[], None] | None = None,
) -> None:
    """Render a clear, non-sensitive error alert with an option to revise the reflection."""
    st.error(message)
    if detail:
        st.caption(detail)
    if on_edit is not None:
        st.button(
            "Revise reflection",
            key="mfvdex_error_edit_btn",
            on_click=on_edit,
        )
