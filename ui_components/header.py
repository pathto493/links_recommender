"""Branded Eagles Wing header and Standard/Technical mode selector."""
from __future__ import annotations

import streamlit as st

from ui_components.constants import MODE_OPTIONS, STANDARD_MODE


def render_header() -> str:
    """Render the Eagles Wing header banner and compact mode selector.

    Returns the currently active mode ("Standard" or "Technical").
    """
    if "view_mode" not in st.session_state:
        st.session_state["view_mode"] = STANDARD_MODE

    st.markdown(
        """
        <div class="ew-header-card">
            <div class="ew-brand-kicker">Eagles Wing &bull; Video Discovery</div>
            <h1 class="ew-brand-title">Find a message for what&rsquo;s on your heart</h1>
            <p class="ew-brand-subtitle">
                Share a brief reflection, prayer, or question to discover relevant messages from
                the Eagles Wing video catalog. Reflections are never stored or logged.
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    col_note, col_mode = st.columns([3, 2], vertical_alignment="center")
    with col_note:
        st.caption("Semantic title matching · Multilingual MiniLM · Private by design")
    with col_mode:
        mode = st.segmented_control(
            "View mode",
            options=list(MODE_OPTIONS),
            default=st.session_state["view_mode"],
            key="view_mode_control",
            label_visibility="collapsed",
        )
        if mode is None:
            mode = STANDARD_MODE
        st.session_state["view_mode"] = mode

    return st.session_state["view_mode"]
