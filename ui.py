"""Eagles Wing ML Recommendation Lab — Streamlit discovery application."""
from __future__ import annotations

import streamlit as st

from engine import inspect_artifacts, recommend_with_metrics
from ui_components.cards import render_recommendation_cards
from ui_components.composer import render_composer
from ui_components.constants import TECHNICAL_MODE
from ui_components.diagnostics import render_diagnostics_panel
from ui_components.header import render_header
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

active_mode = render_header()

reflection_text, top_k, submitted = render_composer()

if submitted:
    st.session_state.pop("last_error", None)
    try:
        with st.spinner("Searching video titles for messages that match your reflection..."):
            outcome = recommend_with_metrics(reflection_text, top_k)
        st.session_state["last_result"] = outcome["response"]
        st.session_state["last_metrics"] = outcome["metrics"]
    except (OSError, ValueError) as exc:
        st.session_state.pop("last_result", None)
        st.session_state.pop("last_metrics", None)
        st.session_state["last_error"] = (
            "Unable to generate recommendations right now.",
            str(exc),
        )
    except Exception:
        st.session_state.pop("last_result", None)
        st.session_state.pop("last_metrics", None)
        st.session_state["last_error"] = (
            "Recommendation service encountered an unexpected error.",
            "Please check the server logs for model-loading or runtime details.",
        )

last_error = st.session_state.get("last_error")
last_result = st.session_state.get("last_result")
last_metrics = st.session_state.get("last_metrics")

if last_error:
    render_error_state(last_error[0], last_error[1])
elif last_result:
    recommendations = last_result.get("recommendations", [])
    if recommendations:
        render_results_header(
            count=len(recommendations),
            match_basis=last_result.get("match_basis"),
        )
        render_recommendation_cards(recommendations, mode=active_mode)
    else:
        render_empty_state()
else:
    render_empty_state()

if active_mode == TECHNICAL_MODE:
    diagnostics = inspect_artifacts()
    render_diagnostics_panel(diagnostics, last_metrics=last_metrics)
