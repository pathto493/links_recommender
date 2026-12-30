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


def _build_youtube_player_html(video_id: str, initial_rate: float = 1.0) -> str:
    """Build a responsive 16:9 YouTube IFrame API player with live 1x / 2x speed toggle.

    Strictly validates video_id (11-char ASCII) so no untrusted input enters the HTML.
    """
    if not is_valid_youtube_id(video_id):
        raise ValueError("Invalid YouTube video ID")
    default_rate = 2 if initial_rate >= 2.0 else 1
    return (
        "<!doctype html><html><head><meta charset='utf-8'>"
        "<meta name='viewport' content='width=device-width,initial-scale=1'>"
        "<style>"
        "*{box-sizing:border-box;margin:0;padding:0;}"
        "html,body{width:100%;background:#141E2D;color:#F3EFE7;font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,sans-serif;overflow:hidden;}"
        ".ew-yt-wrap{width:100%;}"
        ".ew-yt-stage{position:relative;width:100%;height:0;padding-bottom:56.25%;background:#0B111C;border-radius:10px;overflow:hidden;border:1px solid #2C394C;}"
        ".ew-yt-stage iframe,#ew-yt-player{position:absolute;top:0;left:0;width:100% !important;height:100% !important;border:0;display:block;}"
        ".ew-speed-bar{display:flex;align-items:center;justify-content:space-between;gap:8px;padding:8px 2px 2px 2px;}"
        ".ew-speed-label{font-size:12px;font-weight:600;color:#94A3B8;letter-spacing:0.02em;}"
        ".ew-speed-group{display:inline-flex;gap:6px;align-items:center;}"
        ".ew-speed-btn{min-width:52px;min-height:36px;padding:6px 12px;border-radius:999px;border:1px solid #2C394C;background:#1C293B;color:#F3EFE7;font-size:13px;font-weight:650;cursor:pointer;transition:all 120ms ease;}"
        ".ew-speed-btn:hover{border-color:#D4B780;color:#D4B780;}"
        ".ew-speed-btn[aria-pressed='true']{background:#D4B780;color:#0B111C;border-color:#D4B780;}"
        ".ew-speed-btn:focus-visible{outline:2px solid #D4B780;outline-offset:2px;}"
        "</style></head><body>"
        "<div class='ew-yt-wrap'>"
        "<div class='ew-yt-stage'><div id='ew-yt-player'></div></div>"
        "<div class='ew-speed-bar'>"
        "<span class='ew-speed-label'>Playback speed</span>"
        "<div class='ew-speed-group' role='group' aria-label='Playback speed'>"
        "<button id='ew-spd-1' type='button' class='ew-speed-btn' aria-pressed='true'>1&times;</button>"
        "<button id='ew-spd-2' type='button' class='ew-speed-btn' aria-pressed='false'>2&times;</button>"
        "</div></div></div>"
        "<script>"
        "(function(){"
        f"var VIDEO_ID='{video_id}';"
        f"var rate={default_rate};"
        "try{var saved=window.sessionStorage.getItem('ew_playback_rate');"
        "if(saved==='1'||saved==='2'){rate=Number(saved);}}catch(e){}"
        "var player=null;var ready=false;"
        "var b1=document.getElementById('ew-spd-1');"
        "var b2=document.getElementById('ew-spd-2');"
        "function paint(){"
        "b1.setAttribute('aria-pressed',rate===1?'true':'false');"
        "b2.setAttribute('aria-pressed',rate===2?'true':'false');"
        "}"
        "function applyRate(){"
        "if(player&&ready&&typeof player.setPlaybackRate==='function'){"
        "try{player.setPlaybackRate(rate);}catch(e){}"
        "}}"
        "function setRate(next){"
        "rate=next===2?2:1;"
        "try{window.sessionStorage.setItem('ew_playback_rate',String(rate));}catch(e){}"
        "paint();applyRate();"
        "}"
        "b1.addEventListener('click',function(){setRate(1);});"
        "b2.addEventListener('click',function(){setRate(2);});"
        "paint();"
        "function mountPlayer(){"
        "var vars={rel:0,modestbranding:1,playsinline:1,enablejsapi:1};"
        "try{if(window.location.origin&&window.location.origin.indexOf('http')===0){vars.origin=window.location.origin;}}catch(e){}"
        "player=new YT.Player('ew-yt-player',{"
        "videoId:VIDEO_ID,"
        "width:'100%',height:'100%',"
        "playerVars:vars,"
        "events:{"
        "onReady:function(){ready=true;applyRate();},"
        "onStateChange:function(ev){if(ev&&ev.data===1){applyRate();}}"
        "}"
        "});"
        "}"
        "if(window.YT&&window.YT.Player){mountPlayer();}"
        "else{"
        "window.onYouTubeIframeAPIReady=mountPlayer;"
        "var tag=document.createElement('script');"
        "tag.src='https://www.youtube.com/iframe_api';"
        "document.head.appendChild(tag);"
        "}"
        "})();"
        "</script></body></html>"
    )


def _render_video_surface(watch_url: str, title: str, video_id: str | None = None) -> None:
    """Render the single responsive YouTube player with live 1x / 2x speed toggle."""
    resolved_id = video_id
    if not resolved_id and "v=" in watch_url:
        resolved_id = watch_url.split("v=", 1)[1].split("&", 1)[0]

    try:
        if resolved_id and is_valid_youtube_id(resolved_id) and hasattr(st, "iframe"):
            player_html = _build_youtube_player_html(resolved_id)
            st.iframe(
                player_html,
                width="stretch",
                height=255,
                alt=f"Embedded YouTube player for {title}",
            )
        else:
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
        _render_video_surface(watch_url=watch_url, title=title, video_id=video_id)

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
