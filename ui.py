"""Eagles Wing ML Recommendation Lab — Streamlit discovery and embedded viewing application."""
from __future__ import annotations

import streamlit as st

from engine import inspect_artifacts, recommend_with_metrics
from ui_components.cards import render_recommendation_cards
from ui_components.composer import render_composer
from ui_components.constants import TECHNICAL_MODE
from ui_components.diagnostics import render_diagnostics_panel
from ui_components.header import render_header
from ui_components.playback_state import (
    EYPI_ACTIVE_INDEX,
    EYPI_RESULT_GENERATION,
    EYPI_SOURCE,
    EYPI_VIEW,
    SOURCE_RECOMMENDATION,
    VIEW_DISCOVER,
    VIEW_OPTIONS,
    init_playback_state,
    on_recommendations_updated,
    set_active_view,
)
from ui_components.player import render_now_playing_panel, render_watch_by_link_panel
from ui_components.states import (
    render_empty_state,
    render_error_state,
    render_results_header,
)
from ui_components.theme import inject_theme

st.set_page_config(
    page_title="Eagles Wing Video Discovery",
    page_icon="🕊️",
    layout="wide",
    initial_sidebar_state="collapsed",
)

inject_theme()
init_playback_state(st.session_state)

active_mode = render_header()

selected_view = st.segmented_control(
    "Workflow",
    options=list(VIEW_OPTIONS),
    default=st.session_state[EYPI_VIEW],
    key="eypi_view_control",
    label_visibility="collapsed",
)
active_view = set_active_view(st.session_state, selected_view)

if active_view == VIEW_DISCOVER:
    reflection_text, top_k, submitted = render_composer()

    if submitted:
        st.session_state.pop("last_error", None)
        try:
            with st.spinner("Searching video titles for messages that match your reflection..."):
                outcome = recommend_with_metrics(reflection_text, top_k)
            st.session_state["last_result"] = outcome["response"]
            st.session_state["last_metrics"] = outcome["metrics"]
            on_recommendations_updated(st.session_state)
        except (OSError, ValueError) as exc:
            st.session_state.pop("last_result", None)
            st.session_state.pop("last_metrics", None)
            st.session_state["last_error"] = (
                "Unable to generate recommendations right now.",
                str(exc),
            )
            on_recommendations_updated(st.session_state)
        except Exception:
            st.session_state.pop("last_result", None)
            st.session_state.pop("last_metrics", None)
            st.session_state["last_error"] = (
                "Recommendation service encountered an unexpected error.",
                "Please check the server logs for model-loading or runtime details.",
            )
            on_recommendations_updated(st.session_state)

    last_error = st.session_state.get("last_error")
    last_result = st.session_state.get("last_result")
    last_metrics = st.session_state.get("last_metrics")
    recommendations = (
        last_result.get("recommendations", []) if isinstance(last_result, dict) else []
    )

    render_now_playing_panel(recommendations)

    if last_error:
        render_error_state(last_error[0], last_error[1])
    elif last_result:
        if recommendations:
            active_rec_index = (
                st.session_state.get(EYPI_ACTIVE_INDEX)
                if st.session_state.get(EYPI_SOURCE) == SOURCE_RECOMMENDATION
                else None
            )
            render_results_header(
                count=len(recommendations),
                match_basis=last_result.get("match_basis"),
            )
            render_recommendation_cards(
                recommendations,
                mode=active_mode,
                active_index=active_rec_index,
                result_generation=int(st.session_state.get(EYPI_RESULT_GENERATION, 0)),
            )
        else:
            render_empty_state()
    else:
        render_empty_state()
else:
    last_result = st.session_state.get("last_result")
    last_metrics = st.session_state.get("last_metrics")
    recommendations = (
        last_result.get("recommendations", []) if isinstance(last_result, dict) else []
    )

    render_watch_by_link_panel()
    render_now_playing_panel(recommendations)

    if recommendations:
        noun = "recommendation" if len(recommendations) == 1 else "recommendations"
        st.caption(
            f"Your {len(recommendations)} Discover {noun} and reflection remain preserved "
            "when you switch back to Discover."
        )

if active_mode == TECHNICAL_MODE:
    diagnostics = inspect_artifacts()
    render_diagnostics_panel(diagnostics, last_metrics=last_metrics)
