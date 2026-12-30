"""Branded Eagles Wing responsive header, workflow switcher, and Settings popover."""
from __future__ import annotations

import streamlit as st

from ui_components.constants import (
    MODE_OPTIONS,
    STANDARD_MODE,
    TECHNICAL_MODE,
)
from ui_components.playback_state import (
    EYPI_VIEW,
    VIEW_OPTIONS,
    set_active_view,
)


def build_header_html(is_technical: bool = False) -> str:
    """Build clean, zero-indented, blank-line-free header HTML.

    Avoids Markdown 4-space code-block interpretation when optional badges are absent.
    """
    mode_badge = '<span class="ew-mode-pill">Technical</span>' if is_technical else ""
    parts = [
        '<div class="ew-header-card">',
        '<div class="ew-header-top-row">',
        '<div class="ew-brand-kicker">Eagles Wing &bull; Video Discovery</div>',
        mode_badge,
        "</div>",
        '<h1 class="ew-brand-title">Find a message for what&rsquo;s on your heart</h1>',
        '<p class="ew-brand-subtitle">'
        "Share a brief reflection, prayer, or question to discover relevant messages from "
        "the Eagles Wing video catalog. Reflections are never stored or logged."
        "</p>",
        "</div>",
    ]
    return "".join(p for p in parts if p)


def render_header() -> tuple[str, str]:
    """Render the responsive Eagles Wing header, workflow tabs, and Settings popover.

    Returns (active_mode, active_view).
    - Desktop shows the Midnight Gold hero banner with subtitle and privacy note.
    - Mobile compacts the header to a clean wordmark + Settings row and Discover / Watch by Link bar.
    - Standard/Technical mode, privacy details, and title-only matching disclosure live
      inside the accessible Settings popover (always mounted for state continuity).
    """
    if "view_mode" not in st.session_state:
        st.session_state["view_mode"] = STANDARD_MODE

    is_technical = st.session_state.get("view_mode") == TECHNICAL_MODE

    st.markdown(build_header_html(is_technical=is_technical), unsafe_allow_html=True)

    with st.container(
        horizontal=True,
        vertical_alignment="center",
        horizontal_alignment="distribute",
        gap="small",
        key="mfvdex_topbar",
    ):
        selected_view = st.segmented_control(
            "Workflow",
            options=list(VIEW_OPTIONS),
            default=st.session_state[EYPI_VIEW],
            key="eypi_view_control",
            label_visibility="collapsed",
        )
        active_view = set_active_view(st.session_state, selected_view)

        settings_label = "Settings · Tech" if is_technical else "Settings"
        with st.popover(
            settings_label,
            icon=":material/tune:",
            key="mfvdex_settings_popover",
        ):
            st.markdown("**Display mode**")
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

            st.caption(
                "Standard keeps viewing clean. Technical reveals raw cosine similarity "
                "scores and ML runtime diagnostics."
            )
            st.divider()
            st.markdown("**About & privacy**")
            st.caption(
                "• **Title-only matching**: Messages are matched semantically against "
                "indexed video titles using Multilingual MiniLM. Transcripts are not indexed."
            )
            st.caption(
                "• **Private by design**: Reflections, pasted links, and playback "
                "selections stay in session memory only and are never stored or logged."
            )
            st.caption(
                "• **Embedded playback**: Video playback is provided by YouTube and "
                "requires internet access. Use Open on YouTube if an embed is restricted."
            )

    return st.session_state["view_mode"], active_view
