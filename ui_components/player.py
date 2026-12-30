"""Shared dismissible embedded YouTube video modal, integrated queue, and Watch by Link panel."""
from __future__ import annotations

from collections.abc import Sequence
import html
from typing import Any

import streamlit as st

from ui_components.constants import TECHNICAL_MODE
from ui_components.playback_state import (
    EYPI_ACTIVE_INDEX,
    EYPI_ACTIVE_VIDEO,
    EYPI_LINK_ERROR,
    EYPI_LINK_INPUT,
    EYPI_MODAL_VIEW,
    EYPI_RESULT_GENERATION,
    EYPI_SOURCE,
    MODAL_VIEW_PLAYER,
    MODAL_VIEW_QUEUE,
    SOURCE_MANUAL,
    SOURCE_RECOMMENDATION,
    clear_manual_link,
    close_player,
    dismiss_video_modal,
    get_navigation_bounds,
    load_manual_url,
    navigate_next,
    navigate_previous,
    open_modal_queue,
    reconcile_active_selection,
    return_to_modal_player,
    select_recommendation,
)
from youtube_utils import is_valid_youtube_id, youtube_watch_url

LINK_INPUT_WIDGET_KEY = "eypi_link_input_widget"


def _current_recommendations() -> list[dict[str, Any]]:
    last_result = st.session_state.get("last_result")
    if isinstance(last_result, dict):
        recs = last_result.get("recommendations")
        if isinstance(recs, list):
            return recs
    return []


def _handle_close_player() -> None:
    dismiss_video_modal(st.session_state)


def _handle_modal_dismiss() -> None:
    dismiss_video_modal(st.session_state)


def _handle_previous_recommendation() -> None:
    navigate_previous(st.session_state, _current_recommendations())


def _handle_next_recommendation() -> None:
    navigate_next(st.session_state, _current_recommendations())


def _handle_open_modal_queue() -> None:
    open_modal_queue(st.session_state)


def _handle_return_to_player() -> None:
    return_to_modal_player(st.session_state)


def _handle_select_from_queue(index: int) -> None:
    select_recommendation(st.session_state, _current_recommendations(), index)


def _sync_link_input() -> None:
    st.session_state[EYPI_LINK_INPUT] = str(
        st.session_state.get(LINK_INPUT_WIDGET_KEY, "")
    )


def _handle_load_manual_link() -> None:
    raw_url = str(
        st.session_state.get(
            LINK_INPUT_WIDGET_KEY,
            st.session_state.get(EYPI_LINK_INPUT, ""),
        )
    )
    load_manual_url(st.session_state, raw_url)


def _handle_clear_manual_link() -> None:
    clear_manual_link(st.session_state)
    st.session_state[LINK_INPUT_WIDGET_KEY] = ""


def _render_video_surface(watch_url: str, title: str) -> None:
    """Render the single embedded YouTube player via Streamlit's native st.video()."""
    try:
        st.video(
            watch_url,
            alt=f"Embedded YouTube player for {title}",
            width="stretch",
        )
    except Exception:
        st.warning(
            "Unable to load the embedded player right now. "
            "Use Open on YouTube below to watch this video directly."
        )


def _render_player_body(
    recommendations: Sequence[dict[str, Any]] | None,
    mode: str | None,
    in_modal: bool,
) -> bool:
    """Shared body for both the dismissible video modal and controlled inline fallback."""
    reconcile_active_selection(st.session_state, recommendations)
    active = st.session_state.get(EYPI_ACTIVE_VIDEO)
    if not isinstance(active, dict):
        return False

    video_id = active.get("video_id")
    if not is_valid_youtube_id(video_id):
        dismiss_video_modal(st.session_state)
        return False

    assert isinstance(video_id, str)
    watch_url = youtube_watch_url(video_id)
    title = str(active.get("title") or "YouTube Video")
    safe_title = html.escape(title)
    source = st.session_state.get(EYPI_SOURCE)
    channel = active.get("channel")
    show_technical = (mode or st.session_state.get("view_mode")) == TECHNICAL_MODE
    result_generation = int(st.session_state.get(EYPI_RESULT_GENERATION, 0))
    modal_view = st.session_state.get(EYPI_MODAL_VIEW, MODAL_VIEW_PLAYER)

    # Integrated Queue subview inside the same single modal (1.1.1.8)
    if (
        in_modal
        and modal_view == MODAL_VIEW_QUEUE
        and source == SOURCE_RECOMMENDATION
        and recommendations
    ):
        active_idx = st.session_state.get(EYPI_ACTIVE_INDEX)
        total = len(recommendations)
        with st.container(
            horizontal=True,
            wrap=False,
            vertical_alignment="center",
            horizontal_alignment="distribute",
            gap="small",
            key="mfvdex_queue_header",
        ):
            st.markdown(
                f'<div class="ew-player-eyebrow">All {total} messages</div>',
                unsafe_allow_html=True,
            )
            st.button(
                "← Back to video",
                key="mfvdex_modal_back_to_player",
                width="content",
                on_click=_handle_return_to_player,
            )

        for rec_index, item in enumerate(recommendations):
            rank = rec_index + 1
            rec_vid = str(item.get("video_id") or "")
            has_valid_id = is_valid_youtube_id(rec_vid)
            is_selected = has_valid_id and active_idx == rec_index
            rec_title = str(item.get("title") or "Untitled video").strip()
            rec_channel = str(item.get("channel") or item.get("channel_name") or "").strip()

            prefix = f"✓ #{rank} Selected · " if is_selected else f"#{rank} · "
            label = f"{prefix}{rec_title}"
            if rec_channel:
                label += f" ({rec_channel})"
            if show_technical:
                score = item.get("score")
                if isinstance(score, (int, float)):
                    label += f" · {float(score):.4f}"

            st.button(
                label,
                key=f"mfvdex_queue_btn_{result_generation}_{rec_index}",
                type="primary" if is_selected else "secondary",
                width="stretch",
                disabled=not has_valid_id,
                on_click=_handle_select_from_queue,
                args=(rec_index,),
            )
        return True

    # Primary Player subview
    meta_parts: list[str] = []
    if source == SOURCE_RECOMMENDATION:
        nav = get_navigation_bounds(st.session_state, recommendations)
        if nav["position"] is not None and nav["total"]:
            meta_parts.append(f"Recommendation {nav['position']} of {nav['total']}")
        if channel:
            meta_parts.append(str(channel))
        if show_technical and recommendations:
            active_idx = st.session_state.get(EYPI_ACTIVE_INDEX)
            if isinstance(active_idx, int) and 0 <= active_idx < len(recommendations):
                score = recommendations[active_idx].get("score")
                if isinstance(score, (int, float)):
                    meta_parts.append(f"Cosine similarity: {float(score):.4f}")
        meta_parts.append("Selected in player")
    else:
        meta_parts.append("Loaded from a YouTube link")
        nav = None

    safe_meta = " &bull; ".join(html.escape(part) for part in meta_parts)

    with st.container(key="eypi_video_frame"):
        _render_video_surface(watch_url=watch_url, title=title)

    st.markdown(
        f'<div class="ew-player-header">'
        f'<h2 class="ew-player-title">{safe_title}</h2>'
        f'<p class="ew-player-meta">{safe_meta}</p>'
        f"</div>",
        unsafe_allow_html=True,
    )

    if source == SOURCE_RECOMMENDATION and nav is not None:
        total = int(nav["total"] or 0)
        pos = nav["position"]
        with st.container(
            horizontal=True,
            wrap=False,
            vertical_alignment="center",
            horizontal_alignment="distribute",
            gap="small",
            key="mfvdex_watch_nav_row",
        ):
            st.button(
                "← Previous",
                key="eypi_prev_btn",
                width="stretch",
                disabled=not nav["can_prev"],
                on_click=_handle_previous_recommendation,
            )
            st.markdown(
                f'<div class="ew-watch-position">{pos} of {total}</div>',
                unsafe_allow_html=True,
            )
            st.button(
                "Next →",
                key="eypi_next_btn",
                width="stretch",
                disabled=not nav["can_next"],
                on_click=_handle_next_recommendation,
            )

        with st.container(
            horizontal=True,
            wrap=True,
            vertical_alignment="center",
            gap="small",
            key="mfvdex_watch_action_row",
        ):
            if recommendations and in_modal:
                st.button(
                    f"All {total}",
                    key="mfvdex_all_messages_btn",
                    width="content",
                    on_click=_handle_open_modal_queue,
                )
            with st.popover("Share", width="content", key="mfvdex_watch_share"):
                st.code(watch_url, language=None)
            with st.container(key="eypi_player_ext_link", width="content"):
                st.link_button(
                    "Open on YouTube ↗",
                    url=watch_url,
                    width="content",
                )
            if st.button(
                "Close",
                key="eypi_close_player_btn",
                width="content",
                on_click=_handle_close_player,
            ):
                if in_modal:
                    st.rerun()
    else:
        with st.container(
            horizontal=True,
            wrap=True,
            vertical_alignment="center",
            gap="small",
            key="mfvdex_manual_action_row",
        ):
            with st.popover("Share", width="content", key="mfvdex_watch_share"):
                st.code(watch_url, language=None)
            with st.container(key="eypi_player_ext_link", width="content"):
                st.link_button(
                    "Open on YouTube ↗",
                    url=watch_url,
                    width="content",
                )
            if st.button(
                "Close",
                key="eypi_close_player_btn",
                width="content",
                on_click=_handle_close_player,
            ):
                if in_modal:
                    st.rerun()

    st.markdown(
        '<p class="ew-player-fallback-note">'
        "Having trouble playing? Open directly on YouTube. &bull; "
        "Playback is provided by YouTube and requires internet access."
        "</p>",
        unsafe_allow_html=True,
    )
    return True


@st.dialog(
    "Now Playing",
    width="large",
    position="center",
    dismissible=True,
    on_dismiss=_handle_modal_dismiss,
)
def _video_playback_dialog(
    recommendations: list[dict[str, Any]],
    mode: str | None = None,
) -> None:
    """Single shared dismissible video playback & queue modal."""
    _render_player_body(recommendations=recommendations, mode=mode, in_modal=True)


def render_video_modal(
    recommendations: Sequence[dict[str, Any]] | None = None,
    mode: str | None = None,
) -> bool:
    """Open the single shared dismissible video modal when a valid video is active.

    Falls back cleanly to inline render_now_playing_panel only if st.dialog is unavailable.
    Never renders both players simultaneously.
    """
    reconcile_active_selection(st.session_state, recommendations)
    active = st.session_state.get(EYPI_ACTIVE_VIDEO)
    if not isinstance(active, dict) or not is_valid_youtube_id(active.get("video_id")):
        if active is not None:
            dismiss_video_modal(st.session_state)
        return False

    if hasattr(st, "dialog"):
        _video_playback_dialog(list(recommendations or []), mode=mode)
        return True
    return render_now_playing_panel(recommendations=recommendations, mode=mode)


def render_now_playing_panel(
    recommendations: Sequence[dict[str, Any]] | None = None,
    mode: str | None = None,
) -> bool:
    """Controlled inline fallback player panel (used only if modal playback is unavailable)."""
    reconcile_active_selection(st.session_state, recommendations)
    active = st.session_state.get(EYPI_ACTIVE_VIDEO)
    if not isinstance(active, dict) or not is_valid_youtube_id(active.get("video_id")):
        if active is not None:
            close_player(st.session_state)
        return False

    st.markdown('<div id="ew-now-playing"></div>', unsafe_allow_html=True)
    with st.container(key="eypi_now_playing_panel", border=True):
        return _render_player_body(recommendations=recommendations, mode=mode, in_modal=False)


def render_watch_by_link_panel() -> None:
    """Render the Watch by Link manual YouTube URL workflow panel."""
    if LINK_INPUT_WIDGET_KEY not in st.session_state:
        st.session_state[LINK_INPUT_WIDGET_KEY] = str(
            st.session_state.get(EYPI_LINK_INPUT, "")
        )

    with st.container(key="eypi_watch_by_link_panel", border=True):
        st.markdown(
            '<div class="ew-link-header">'
            '<h2 class="ew-link-heading">Watch a YouTube Video</h2>'
            '<p class="ew-link-subtitle">Paste a YouTube video link to watch it here.</p>'
            "</div>",
            unsafe_allow_html=True,
        )

        link_val = st.text_input(
            "Paste YouTube link",
            key=LINK_INPUT_WIDGET_KEY,
            placeholder="https://www.youtube.com/watch?v=...",
            on_change=_sync_link_input,
        )
        st.session_state[EYPI_LINK_INPUT] = str(link_val or "")

        st.caption(
            "Accepts standard YouTube links, Shorts, youtu.be links, and supported live "
            "video links. Timestamps and playlist parameters are ignored during loading."
        )

        with st.container(
            horizontal=True,
            wrap=True,
            vertical_alignment="center",
            gap="small",
            key="mfvdex_link_actions",
        ):
            st.button(
                "Load Video",
                key="eypi_load_link_btn",
                type="primary",
                width="content",
                on_click=_handle_load_manual_link,
            )
            has_manual_active = st.session_state.get(EYPI_SOURCE) == SOURCE_MANUAL
            has_input_or_err = bool(link_val) or bool(
                st.session_state.get(EYPI_LINK_ERROR)
            )
            st.button(
                "Clear Link",
                key="eypi_clear_link_btn",
                width="content",
                disabled=not (has_input_or_err or has_manual_active),
                on_click=_handle_clear_manual_link,
            )

        link_error = st.session_state.get(EYPI_LINK_ERROR)
        if link_error:
            st.error(str(link_error))
