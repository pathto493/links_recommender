"""Eagles Wing ML Recommendation Lab — Mobile-first discovery and embedded viewing app."""
from __future__ import annotations

import streamlit as st

from engine import inspect_artifacts, recommend_with_metrics
from ui_components.cards import render_recommendation_cards
from ui_components.composer import COUNT_KEY, REFLECTION_KEY, render_composer
from ui_components.constants import DEFAULT_RESULT_COUNT, TECHNICAL_MODE, TOPIC_CHIPS
from ui_components.diagnostics import render_diagnostics_panel
from ui_components.header import render_header
from ui_components.playback_state import (
    EYPI_ACTIVE_INDEX,
    EYPI_ACTIVE_VIDEO,
    EYPI_COMPOSER_EXPANDED,
    EYPI_LAST_BROWSED_INDEX,
    EYPI_RESULT_GENERATION,
    EYPI_SOURCE,
    EYPI_SUBMITTED_TOPIC,
    SOURCE_MANUAL,
    SOURCE_RECOMMENDATION,
    VIEW_DISCOVER,
    init_playback_state,
    on_recommendations_updated,
    on_reflection_cleared,
    on_search_succeeded,
    open_edit_search,
    reconcile_active_selection,
    select_recommendation,
)
from ui_components.player import render_now_playing_panel, render_watch_by_link_panel
from ui_components.states import (
    render_collapsed_search_summary,
    render_empty_state,
    render_error_state,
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

active_mode, active_view = render_header()


def _handle_open_edit_search() -> None:
    open_edit_search(st.session_state)


def _handle_clear_from_summary() -> None:
    st.session_state[REFLECTION_KEY] = ""
    st.session_state.pop("last_result", None)
    st.session_state.pop("last_metrics", None)
    st.session_state.pop("last_error", None)
    on_reflection_cleared(st.session_state)


def _handle_resume_last_viewed() -> None:
    last_res = st.session_state.get("last_result")
    recs = last_res.get("recommendations", []) if isinstance(last_res, dict) else []
    last_idx = st.session_state.get(EYPI_LAST_BROWSED_INDEX)
    if isinstance(last_idx, int):
        select_recommendation(st.session_state, recs, last_idx)


def _handle_submit_search() -> None:
    reflection_text = str(st.session_state.get(REFLECTION_KEY, ""))
    top_k = int(st.session_state.get(COUNT_KEY, DEFAULT_RESULT_COUNT))
    st.session_state.pop("last_error", None)
    try:
        outcome = recommend_with_metrics(reflection_text, top_k)
        st.session_state["last_result"] = outcome["response"]
        st.session_state["last_metrics"] = outcome["metrics"]
        on_recommendations_updated(st.session_state)
        new_recs = (
            outcome["response"].get("recommendations", [])
            if isinstance(outcome.get("response"), dict)
            else []
        )
        on_search_succeeded(
            st.session_state,
            submitted_text=reflection_text,
            topic_chips=TOPIC_CHIPS,
            has_results=bool(new_recs),
        )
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


last_result = st.session_state.get("last_result")
last_metrics = st.session_state.get("last_metrics")
recommendations = (
    last_result.get("recommendations", []) if isinstance(last_result, dict) else []
)
reconcile_active_selection(st.session_state, recommendations)

has_active_video = isinstance(st.session_state.get(EYPI_ACTIVE_VIDEO), dict)
active_source = st.session_state.get(EYPI_SOURCE)

if active_view == VIEW_DISCOVER:
    # Presentation State 3: Focused Watch (when a recommendation or active video is playing)
    if has_active_video and active_source == SOURCE_RECOMMENDATION:
        render_now_playing_panel(recommendations, mode=active_mode)
    else:
        # Show manual player at top if user switched back to Discover with a manual video open
        if has_active_video and active_source == SOURCE_MANUAL:
            render_now_playing_panel(recommendations, mode=active_mode)

        has_results = bool(recommendations)
        composer_expanded = bool(st.session_state.get(EYPI_COMPOSER_EXPANDED, True)) or not has_results

        # Presentation State 1: Discover (Composer)
        if composer_expanded:
            render_composer(
                has_existing_results=has_results,
                on_submit=_handle_submit_search,
            )

        last_error = st.session_state.get("last_error")
        last_result = st.session_state.get("last_result")
        last_metrics = st.session_state.get("last_metrics")
        recommendations = (
            last_result.get("recommendations", []) if isinstance(last_result, dict) else []
        )
        has_results = bool(recommendations)
        composer_expanded = bool(st.session_state.get(EYPI_COMPOSER_EXPANDED, True)) or not has_results

        # Presentation State 2: Results (collapsed search summary + ranked list)
        if last_error:
            render_error_state(
                last_error[0],
                last_error[1],
                on_edit=_handle_open_edit_search if not composer_expanded else None,
            )
        elif last_result is not None:
            if has_results:
                last_browsed_idx = st.session_state.get(EYPI_LAST_BROWSED_INDEX)
                valid_last_rank = (
                    last_browsed_idx + 1
                    if isinstance(last_browsed_idx, int)
                    and 0 <= last_browsed_idx < len(recommendations)
                    else None
                )
                if not composer_expanded:
                    render_collapsed_search_summary(
                        count=len(recommendations),
                        submitted_topic=st.session_state.get(EYPI_SUBMITTED_TOPIC),
                        match_basis=last_result.get("match_basis"),
                        on_edit_search=_handle_open_edit_search,
                        on_clear=_handle_clear_from_summary,
                        last_browsed_rank=valid_last_rank,
                        on_resume_last=_handle_resume_last_viewed,
                    )
                active_rec_index = (
                    st.session_state.get(EYPI_ACTIVE_INDEX)
                    if st.session_state.get(EYPI_SOURCE) == SOURCE_RECOMMENDATION
                    else None
                )
                render_recommendation_cards(
                    recommendations,
                    mode=active_mode,
                    active_index=active_rec_index,
                    result_generation=int(st.session_state.get(EYPI_RESULT_GENERATION, 0)),
                    last_browsed_index=last_browsed_idx if isinstance(last_browsed_idx, int) else None,
                )
            else:
                render_empty_state(
                    has_submitted=True,
                    on_edit=_handle_open_edit_search if not composer_expanded else None,
                )
        else:
            render_empty_state(has_submitted=False)
else:
    # Watch by Link workflow
    if has_active_video and active_source == SOURCE_MANUAL:
        render_now_playing_panel(recommendations, mode=active_mode)
        render_watch_by_link_panel()
    else:
        render_watch_by_link_panel()
        if has_active_video:
            render_now_playing_panel(recommendations, mode=active_mode)

    if recommendations:
        noun = "message" if len(recommendations) == 1 else "messages"
        st.caption(
            f"Your {len(recommendations)} Discover {noun} and reflection remain preserved "
            "when you switch back to Discover."
        )

if active_mode == TECHNICAL_MODE:
    diagnostics = inspect_artifacts()
    render_diagnostics_panel(diagnostics, last_metrics=last_metrics)
