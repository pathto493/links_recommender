"""Reusable shared embedded YouTube player and Watch by Link workflow panel."""
from __future__ import annotations

from collections.abc import Sequence
import html
from typing import Any

import streamlit as st

from ui_components.playback_state import (
    EYPI_ACTIVE_VIDEO,
    EYPI_LINK_ERROR,
    EYPI_LINK_INPUT,
    EYPI_SOURCE,
    SOURCE_MANUAL,
    SOURCE_RECOMMENDATION,
    clear_manual_link,
    close_player,
    get_navigation_bounds,
    load_manual_url,
    navigate_next,
    navigate_previous,
    reconcile_active_selection,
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
    close_player(st.session_state)


def _handle_previous_recommendation() -> None:
    navigate_previous(st.session_state, _current_recommendations())


def _handle_next_recommendation() -> None:
    navigate_next(st.session_state, _current_recommendations())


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
    """Render the embedded YouTube player via Streamlit's native st.video().

    Isolated in a dedicated helper so a future official YouTube IFrame Player API
    adapter (v1.1+) can be introduced without rewriting the surrounding panel.
    """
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


def render_now_playing_panel(
    recommendations: Sequence[dict[str, Any]] | None = None,
) -> bool:
    """Render the single shared Now Playing panel when a valid video is selected.

    Returns True if the player panel was rendered, False otherwise.
    """
    reconcile_active_selection(st.session_state, recommendations)
    active = st.session_state.get(EYPI_ACTIVE_VIDEO)
    if not isinstance(active, dict):
        return False

    video_id = active.get("video_id")
    if not is_valid_youtube_id(video_id):
        close_player(st.session_state)
        return False

    assert isinstance(video_id, str)
    watch_url = youtube_watch_url(video_id)
    title = str(active.get("title") or "YouTube Video")
    safe_title = html.escape(title)
    source = st.session_state.get(EYPI_SOURCE)
    channel = active.get("channel")

    meta_parts: list[str] = []
    if source == SOURCE_RECOMMENDATION:
        nav = get_navigation_bounds(st.session_state, recommendations)
        if nav["position"] is not None and nav["total"]:
            meta_parts.append(f"Recommendation {nav['position']} of {nav['total']}")
        if channel:
            meta_parts.append(str(channel))
        meta_parts.append("Playing from your recommendations")
    else:
        meta_parts.append("Loaded from a YouTube link")
        nav = None

    safe_meta = " &bull; ".join(html.escape(part) for part in meta_parts)

    st.markdown('<div id="ew-now-playing"></div>', unsafe_allow_html=True)

    with st.container(key="eypi_now_playing_panel", border=True):
        hdr_left, hdr_close = st.columns([5.2, 1.1], vertical_alignment="top")
        with hdr_left:
            st.markdown(
                f"""
                <div class="ew-player-header">
                    <div class="ew-player-eyebrow">Now Playing</div>
                    <h2 class="ew-player-title">{safe_title}</h2>
                    <p class="ew-player-meta">{safe_meta}</p>
                </div>
                """,
                unsafe_allow_html=True,
            )
        with hdr_close:
            st.button(
                "Close",
                key="eypi_close_player_btn",
                width="stretch",
                on_click=_handle_close_player,
            )

        with st.container(key="eypi_video_frame"):
            _render_video_surface(watch_url=watch_url, title=title)

        if source == SOURCE_RECOMMENDATION and nav is not None:
            col_prev, col_next, col_share, col_ext = st.columns(
                [1.15, 1.15, 1.1, 1.8],
                gap="small",
                vertical_alignment="center",
            )
            with col_prev:
                st.button(
                    "← Previous",
                    key="eypi_prev_btn",
                    width="stretch",
                    disabled=not nav["can_prev"],
                    on_click=_handle_previous_recommendation,
                )
            with col_next:
                st.button(
                    "Next →",
                    key="eypi_next_btn",
                    width="stretch",
                    disabled=not nav["can_next"],
                    on_click=_handle_next_recommendation,
                )
            with col_share:
                with st.popover("Share", width="stretch"):
                    st.caption("Copy YouTube link")
                    st.code(watch_url, language=None)
            with col_ext:
                with st.container(key="eypi_player_ext_link"):
                    st.link_button(
                        "Open on YouTube ↗",
                        url=watch_url,
                        width="stretch",
                    )
        else:
            col_share, col_ext, _ = st.columns(
                [1.2, 1.9, 2.1],
                gap="small",
                vertical_alignment="center",
            )
            with col_share:
                with st.popover("Share", width="stretch"):
                    st.caption("Copy YouTube link")
                    st.code(watch_url, language=None)
            with col_ext:
                with st.container(key="eypi_player_ext_link"):
                    st.link_button(
                        "Open on YouTube ↗",
                        url=watch_url,
                        width="stretch",
                    )

        st.markdown(
            '<p class="ew-player-fallback-note">'
            "Having trouble playing this video? Open it directly on YouTube. &bull; "
            "Video playback is provided by YouTube and requires internet access."
            "</p>",
            unsafe_allow_html=True,
        )

    return True


def render_watch_by_link_panel() -> None:
    """Render the Watch by Link manual YouTube URL workflow panel."""
    if LINK_INPUT_WIDGET_KEY not in st.session_state:
        st.session_state[LINK_INPUT_WIDGET_KEY] = str(
            st.session_state.get(EYPI_LINK_INPUT, "")
        )

    with st.container(key="eypi_watch_by_link_panel", border=True):
        st.markdown(
            """
            <div class="ew-link-header">
                <h2 class="ew-link-heading">Watch a YouTube Video</h2>
                <p class="ew-link-subtitle">
                    Paste a YouTube video link to watch it here.
                </p>
            </div>
            """,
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

        col_load, col_clear, _ = st.columns(
            [1.6, 1.3, 3.1],
            gap="small",
            vertical_alignment="center",
        )
        with col_load:
            st.button(
                "Load Video",
                key="eypi_load_link_btn",
                type="primary",
                width="stretch",
                on_click=_handle_load_manual_link,
            )
        with col_clear:
            has_manual_active = st.session_state.get(EYPI_SOURCE) == SOURCE_MANUAL
            has_input_or_err = bool(link_val) or bool(
                st.session_state.get(EYPI_LINK_ERROR)
            )
            st.button(
                "Clear Link",
                key="eypi_clear_link_btn",
                width="stretch",
                disabled=not (has_input_or_err or has_manual_active),
                on_click=_handle_clear_manual_link,
            )

        link_error = st.session_state.get(EYPI_LINK_ERROR)
        if link_error:
            st.error(str(link_error))
