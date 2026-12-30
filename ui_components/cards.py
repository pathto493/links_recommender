"""Responsive recommendation list/grid with explicit Watch CTA and compact More menu."""
from __future__ import annotations

import html
from typing import Any

import streamlit as st

from ui_components.constants import (
    TECHNICAL_MODE,
    is_valid_youtube_id,
    youtube_thumbnail_url,
    youtube_watch_url,
)
from ui_components.playback_state import select_recommendation


def _on_select_recommendation_card(index: int) -> None:
    last_result = st.session_state.get("last_result")
    recs = last_result.get("recommendations", []) if isinstance(last_result, dict) else []
    select_recommendation(st.session_state, recs, index)


def _render_thumb_inner(video_id: str, safe_title: str) -> str:
    thumb_url = youtube_thumbnail_url(video_id)
    if thumb_url:
        return (
            '<div class="ew-thumb-fallback">'
            "<span>Eagles Wing</span>"
            '<span class="ew-thumb-fallback-sub">Preview unavailable</span>'
            "</div>"
            f'<img class="ew-thumb-img" src="{html.escape(thumb_url)}" '
            f'alt="Video thumbnail for {safe_title}" loading="lazy" />'
        )
    return (
        '<div class="ew-thumb-fallback">'
        "<span>Eagles Wing</span>"
        '<span class="ew-thumb-fallback-sub">Preview unavailable</span>'
        "</div>"
    )


def _render_card_html(
    item: dict[str, Any],
    rank: int,
    show_technical: bool,
    is_selected: bool = False,
) -> str:
    """Render full card header HTML (preserved for backward compatibility and unit tests)."""
    video_id = str(item.get("video_id") or "")
    raw_title = str(item.get("title") or "Untitled video")
    safe_title = html.escape(raw_title)
    thumb_markup = _render_thumb_inner(video_id, safe_title)

    selected_badge = '<span class="ew-selected-badge">Selected</span>' if is_selected else ""
    selected_row = (
        '<div class="ew-selected-row">'
        '<span class="ew-selected-text">Selected in player</span>'
        '<a class="ew-jump-link" href="#ew-now-playing">Jump to player &uarr;</a>'
        "</div>"
        if is_selected
        else ""
    )

    if show_technical:
        score = item.get("score")
        score_text = f"{float(score):.4f}" if isinstance(score, (int, float)) else "N/A"
        meta_markup = (
            '<p class="ew-card-meta">Matched on indexed video title</p>'
            f'<div class="ew-card-score-pill">Cosine similarity: {score_text}</div>'
        )
    else:
        meta_markup = '<p class="ew-card-meta">Matched by semantic similarity to video title</p>'

    card_cls = "ew-card-top ew-card-top--selected" if is_selected else "ew-card-top"

    return (
        f'<div class="{card_cls}">'
        '<div class="ew-thumb-frame">'
        f"{thumb_markup}"
        f'<span class="ew-rank-badge">#{rank}</span>'
        f"{selected_badge}"
        "</div>"
        '<div class="ew-card-body">'
        f"{selected_row}"
        f'<h3 class="ew-card-title" title="{safe_title}">{safe_title}</h3>'
        f"{meta_markup}"
        "</div></div>"
    )


def _render_rec_preview_html(
    item: dict[str, Any],
    rank: int,
    show_technical: bool = False,
    is_selected: bool = False,
    is_last_viewed: bool = False,
) -> str:
    """Render non-overlapping thumbnail + readable title block (horizontal on mobile, vertical on desktop)."""
    video_id = str(item.get("video_id") or "")
    raw_title = str(item.get("title") or "Untitled video").strip()
    safe_title = html.escape(raw_title)
    channel = str(item.get("channel") or item.get("channel_name") or "").strip()
    thumb_markup = _render_thumb_inner(video_id, safe_title)

    status_pill = ""
    if is_selected:
        status_pill = '<span class="ew-inline-status ew-inline-status--selected">✓ Selected</span>'
    elif is_last_viewed:
        status_pill = '<span class="ew-inline-status ew-inline-status--last">Last viewed</span>'

    sub_parts: list[str] = []
    if channel:
        sub_parts.append(html.escape(channel))
    sub_html = f'<div class="ew-rec-sub">{" &bull; ".join(sub_parts)}</div>' if sub_parts else ""

    tech_html = ""
    if show_technical:
        score = item.get("score")
        score_text = f"{float(score):.4f}" if isinstance(score, (int, float)) else "N/A"
        tech_html = f'<div class="ew-card-score-pill">Cosine similarity: {score_text}</div>'

    preview_cls = "ew-rec-preview ew-rec-preview--selected" if is_selected else "ew-rec-preview"
    return (
        f'<div class="{preview_cls}">'
        '<div class="ew-rec-thumb">'
        f"{thumb_markup}"
        f'<span class="ew-rank-badge">#{rank}</span>'
        "</div>"
        '<div class="ew-rec-info">'
        f"{status_pill}"
        f'<h3 class="ew-rec-title" title="{safe_title}">{safe_title}</h3>'
        f"{sub_html}"
        f"{tech_html}"
        "</div></div>"
    )


def _render_more_popover(
    item: dict[str, Any],
    rec_index: int,
    watch_url: str,
    show_technical: bool,
    popover_key: str,
    result_generation: int,
) -> None:
    """Compact secondary action popover (no oversized headings or forced raw URLs)."""
    with st.popover(
        "⋯",
        key=popover_key,
        help="More actions: Watch Here, Share link, Open on YouTube",
        width="content",
    ):
        st.button(
            "▶ Watch Here",
            key=f"mfvdex_more_watch_{result_generation}_{rec_index}",
            type="secondary",
            width="stretch",
            on_click=_on_select_recommendation_card,
            args=(rec_index,),
        )
        with st.expander("Share / Copy link", expanded=False):
            st.code(watch_url, language=None)
        st.link_button(
            "Open on YouTube ↗",
            url=watch_url,
            width="stretch",
        )
        if show_technical:
            score = item.get("score")
            score_text = f"{float(score):.4f}" if isinstance(score, (int, float)) else "N/A"
            st.caption(f"Cosine similarity: {score_text} · Matched on video title")


def render_recommendation_cards(
    recommendations: list[dict[str, Any]],
    mode: str,
    active_index: int | None = None,
    result_generation: int = 0,
    last_browsed_index: int | None = None,
) -> None:
    """Render recommendations as compact mobile rows and a 3-column desktop / 2-column tablet grid."""
    show_technical = mode == TECHNICAL_MODE
    cols_per_row = 3

    with st.container(key="eypi_cards_grid"):
        for row_start in range(0, len(recommendations), cols_per_row):
            row_items = recommendations[row_start : row_start + cols_per_row]
            cols = st.columns(cols_per_row, gap="medium")
            for col_idx, item in enumerate(row_items):
                rec_index = row_start + col_idx
                rank = rec_index + 1
                video_id = str(item.get("video_id") or "")
                has_valid_id = is_valid_youtube_id(video_id)
                is_selected = has_valid_id and active_index == rec_index
                is_last_viewed = (
                    has_valid_id
                    and not is_selected
                    and last_browsed_index == rec_index
                )

                with cols[col_idx]:
                    card_key = f"mfvdex_rec_card_{result_generation}_{rec_index}"
                    with st.container(border=True, key=card_key):
                        st.markdown(
                            _render_rec_preview_html(
                                item=item,
                                rank=rank,
                                show_technical=show_technical,
                                is_selected=is_selected,
                                is_last_viewed=is_last_viewed,
                            ),
                            unsafe_allow_html=True,
                        )

                        with st.container(
                            horizontal=True,
                            wrap=False,
                            vertical_alignment="center",
                            gap="small",
                            key=f"mfvdex_rec_actions_{result_generation}_{rec_index}",
                        ):
                            if has_valid_id:
                                watch_url = youtube_watch_url(video_id)
                                st.button(
                                    "✓ Selected" if is_selected else "▶ Watch",
                                    key=f"eypi_watch_btn_{result_generation}_{rec_index}",
                                    type="primary",
                                    width="stretch",
                                    on_click=_on_select_recommendation_card,
                                    args=(rec_index,),
                                )
                                _render_more_popover(
                                    item=item,
                                    rec_index=rec_index,
                                    watch_url=watch_url,
                                    show_technical=show_technical,
                                    popover_key=f"mfvdex_more_{result_generation}_{rec_index}",
                                    result_generation=result_generation,
                                )
                            else:
                                st.button(
                                    "Video unavailable",
                                    key=f"eypi_watch_btn_{result_generation}_{rec_index}",
                                    type="secondary",
                                    width="stretch",
                                    disabled=True,
                                )
