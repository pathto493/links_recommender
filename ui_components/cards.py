"""Responsive recommendation result cards with thumbnail fallback and share action."""
from __future__ import annotations

import html
from typing import Any

import streamlit as st

from ui_components.constants import (
    TECHNICAL_MODE,
    youtube_thumbnail_url,
    youtube_watch_url,
)


def _render_card_html(item: dict[str, Any], rank: int, show_technical: bool) -> str:
    video_id = str(item.get("video_id") or "")
    raw_title = str(item.get("title") or "Untitled video")
    safe_title = html.escape(raw_title)
    thumb_url = youtube_thumbnail_url(video_id)

    if thumb_url:
        # Pure CSS-layered thumbnail with branded fallback underneath (no inline JS required).
        thumb_markup = (
            '<div class="ew-thumb-fallback">'
            '<span>Eagles Wing Video</span>'
            '<span style="font-weight:400;opacity:0.85;">Preview unavailable</span>'
            '</div>'
            f'<img class="ew-thumb-img" src="{html.escape(thumb_url)}" '
            f'alt="Video thumbnail for {safe_title}" loading="lazy" />'
        )
    else:
        thumb_markup = (
            '<div class="ew-thumb-fallback">'
            '<span>Eagles Wing Video</span>'
            '<span style="font-weight:400;opacity:0.85;">Preview unavailable</span>'
            '</div>'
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

    return (
        '<div class="ew-card-top">'
        '  <div class="ew-thumb-frame">'
        f'    {thumb_markup}'
        f'    <span class="ew-rank-badge">#{rank}</span>'
        '  </div>'
        '  <div class="ew-card-body">'
        f'    <h3 class="ew-card-title" title="{safe_title}">{safe_title}</h3>'
        f'    {meta_markup}'
        '  </div>'
        '</div>'
    )


def render_recommendation_cards(recommendations: list[dict[str, Any]], mode: str) -> None:
    """Render recommendations in a responsive 3-column desktop / stacked mobile grid."""
    show_technical = mode == TECHNICAL_MODE
    cols_per_row = 3

    for row_start in range(0, len(recommendations), cols_per_row):
        row_items = recommendations[row_start : row_start + cols_per_row]
        cols = st.columns(cols_per_row, gap="medium")
        for col_idx, item in enumerate(row_items):
            rank = row_start + col_idx + 1
            video_id = str(item.get("video_id") or "")
            watch_url = youtube_watch_url(video_id)

            with cols[col_idx]:
                st.markdown(
                    _render_card_html(item, rank=rank, show_technical=show_technical),
                    unsafe_allow_html=True,
                )
                act_watch, act_share = st.columns([3, 1.4], gap="small")
                with act_watch:
                    st.link_button(
                        "Watch on YouTube",
                        url=watch_url,
                        use_container_width=True,
                    )
                with act_share:
                    with st.popover("Share", use_container_width=True):
                        st.caption("Copy YouTube link")
                        st.code(watch_url, language=None)
