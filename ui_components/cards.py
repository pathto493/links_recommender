"""Responsive recommendation result cards with embedded playback, thumbnail fallback, and share action."""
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


def _render_card_html(
    item: dict[str, Any],
    rank: int,
    show_technical: bool,
    is_selected: bool = False,
) -> str:
    video_id = str(item.get("video_id") or "")
    raw_title = str(item.get("title") or "Untitled video")
    safe_title = html.escape(raw_title)
    thumb_url = youtube_thumbnail_url(video_id)

    if thumb_url:
        # Pure CSS-layered thumbnail with branded fallback underneath (no inline JS required).
        thumb_markup = (
            '<div class="ew-thumb-fallback">'
            "<span>Eagles Wing Video</span>"
            '<span class="ew-thumb-fallback-sub">Preview unavailable</span>'
            "</div>"
            f'<img class="ew-thumb-img" src="{html.escape(thumb_url)}" '
            f'alt="Video thumbnail for {safe_title}" loading="lazy" />'
        )
    else:
        thumb_markup = (
            '<div class="ew-thumb-fallback">'
            "<span>Eagles Wing Video</span>"
            '<span class="ew-thumb-fallback-sub">Preview unavailable</span>'
            "</div>"
        )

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
        '  <div class="ew-thumb-frame">'
        f"    {thumb_markup}"
        f'    <span class="ew-rank-badge">#{rank}</span>'
        f"    {selected_badge}"
        "  </div>"
        '  <div class="ew-card-body">'
        f"    {selected_row}"
        f'    <h3 class="ew-card-title" title="{safe_title}">{safe_title}</h3>'
        f"    {meta_markup}"
        "  </div>"
        "</div>"
    )


def render_recommendation_cards(
    recommendations: list[dict[str, Any]],
    mode: str,
    active_index: int | None = None,
    result_generation: int = 0,
) -> None:
    """Render recommendations in a responsive 3-column desktop / stacked mobile grid."""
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

                with cols[col_idx]:
                    st.markdown(
                        _render_card_html(
                            item,
                            rank=rank,
                            show_technical=show_technical,
                            is_selected=is_selected,
                        ),
                        unsafe_allow_html=True,
                    )
                    if has_valid_id:
                        watch_url = youtube_watch_url(video_id)
                        act_watch, act_share = st.columns([2.6, 1.4], gap="small")
                        with act_watch:
                            st.button(
                                "✓ Selected" if is_selected else "▶ Watch Here",
                                key=f"eypi_watch_btn_{result_generation}_{rec_index}",
                                type="primary",
                                width="stretch",
                                on_click=_on_select_recommendation_card,
                                args=(rec_index,),
                            )
                        with act_share:
                            with st.popover("Share", width="stretch"):
                                st.caption("Copy YouTube link")
                                st.code(watch_url, language=None)
                        st.link_button(
                            "Open on YouTube ↗",
                            url=watch_url,
                            width="stretch",
                        )
                    else:
                        st.button(
                            "▶ Watch Here",
                            key=f"eypi_watch_btn_{result_generation}_{rec_index}",
                            type="secondary",
                            width="stretch",
                            disabled=True,
                        )
                        st.caption("Video link unavailable")
