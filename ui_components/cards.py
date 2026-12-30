"""Responsive recommendation list/grid with compact mobile rows, desktop cards, and More menu."""
from __future__ import annotations

from collections.abc import Callable, Sequence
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


def _render_compact_thumb_html(
    item: dict[str, Any],
    rank: int,
    is_selected: bool = False,
    is_last_viewed: bool = False,
) -> str:
    video_id = str(item.get("video_id") or "")
    raw_title = str(item.get("title") or "Untitled video")
    safe_title = html.escape(raw_title)
    thumb_markup = _render_thumb_inner(video_id, safe_title)

    status_badge = ""
    if is_selected:
        status_badge = '<span class="ew-selected-badge">Selected</span>'
    elif is_last_viewed:
        status_badge = '<span class="ew-last-viewed-badge">Last viewed</span>'

    frame_cls = "ew-compact-thumb ew-compact-thumb--selected" if is_selected else "ew-compact-thumb"
    return (
        f'<div class="{frame_cls}">'
        f"  {thumb_markup}"
        f'  <span class="ew-rank-badge">#{rank}</span>'
        f"  {status_badge}"
        "</div>"
    )


def _format_row_button_label(
    item: dict[str, Any],
    has_valid_id: bool,
    is_selected: bool,
    is_last_viewed: bool,
    show_technical: bool,
) -> str:
    raw_title = str(item.get("title") or "Untitled video").strip()
    channel = str(item.get("channel") or item.get("channel_name") or "").strip()

    if not has_valid_id:
        return f"{raw_title} — Video unavailable"

    prefix = "✓ Selected · " if is_selected else "▶ "
    parts = [f"{prefix}{raw_title}"]

    meta_bits: list[str] = []
    if is_last_viewed and not is_selected:
        meta_bits.append("Last viewed")
    if channel:
        meta_bits.append(channel)
    if show_technical:
        score = item.get("score")
        if isinstance(score, (int, float)):
            meta_bits.append(f"sim {float(score):.4f}")

    if meta_bits:
        parts.append(" · ".join(meta_bits))
    return "\n".join(parts)


def _render_more_popover(
    item: dict[str, Any],
    rank: int,
    watch_url: str,
    show_technical: bool,
    popover_key: str,
) -> None:
    raw_title = str(item.get("title") or "Untitled video")
    with st.popover(
        "⋯",
        key=popover_key,
        help="More actions: share, open on YouTube, and match details",
        width="content",
    ):
        st.markdown(f"**#{rank} · {raw_title}**")
        if show_technical:
            score = item.get("score")
            score_text = f"{float(score):.4f}" if isinstance(score, (int, float)) else "N/A"
            st.markdown(
                f'<div class="ew-card-score-pill">Cosine similarity: {score_text}</div>',
                unsafe_allow_html=True,
            )
        st.caption("Matched by semantic similarity to indexed video title.")
        st.caption("Copy canonical YouTube link")
        st.code(watch_url, language=None)
        st.link_button(
            "Open on YouTube ↗",
            url=watch_url,
            width="stretch",
        )


def render_recommendation_cards(
    recommendations: list[dict[str, Any]],
    mode: str,
    active_index: int | None = None,
    result_generation: int = 0,
    last_browsed_index: int | None = None,
) -> None:
    """Render recommendations as a compact ranked list on mobile and a 3-col grid on desktop."""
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
                        with st.container(
                            horizontal=True,
                            wrap=False,
                            vertical_alignment="center",
                            gap="small",
                            key=f"mfvdex_rec_row_{result_generation}_{rec_index}",
                        ):
                            st.markdown(
                                _render_compact_thumb_html(
                                    item,
                                    rank=rank,
                                    is_selected=is_selected,
                                    is_last_viewed=is_last_viewed,
                                ),
                                unsafe_allow_html=True,
                            )

                            btn_label = _format_row_button_label(
                                item=item,
                                has_valid_id=has_valid_id,
                                is_selected=is_selected,
                                is_last_viewed=is_last_viewed,
                                show_technical=show_technical,
                            )
                            st.button(
                                btn_label,
                                key=f"eypi_watch_btn_{result_generation}_{rec_index}",
                                type="primary" if is_selected else "secondary",
                                width="stretch",
                                disabled=not has_valid_id,
                                on_click=_on_select_recommendation_card,
                                args=(rec_index,),
                            )

                            if has_valid_id:
                                watch_url = youtube_watch_url(video_id)
                                _render_more_popover(
                                    item=item,
                                    rank=rank,
                                    watch_url=watch_url,
                                    show_technical=show_technical,
                                    popover_key=f"mfvdex_more_{result_generation}_{rec_index}",
                                )


def render_compact_recommendation_rows(
    recommendations: Sequence[dict[str, Any]],
    indices: Sequence[int],
    active_index: int | None,
    result_generation: int,
    key_prefix: str,
    on_select: Callable[[int], None],
    show_technical: bool = False,
) -> None:
    """Render compact ranked rows for the Watch queue dialog and Up Next strip."""
    for rec_index in indices:
        if rec_index < 0 or rec_index >= len(recommendations):
            continue
        item = recommendations[rec_index]
        rank = rec_index + 1
        video_id = str(item.get("video_id") or "")
        has_valid_id = is_valid_youtube_id(video_id)
        is_selected = has_valid_id and active_index == rec_index

        with st.container(
            border=True,
            key=f"{key_prefix}_card_{result_generation}_{rec_index}",
        ):
            with st.container(
                horizontal=True,
                wrap=False,
                vertical_alignment="center",
                gap="small",
                key=f"{key_prefix}_row_{result_generation}_{rec_index}",
            ):
                st.markdown(
                    _render_compact_thumb_html(
                        item,
                        rank=rank,
                        is_selected=is_selected,
                    ),
                    unsafe_allow_html=True,
                )
                btn_label = _format_row_button_label(
                    item=item,
                    has_valid_id=has_valid_id,
                    is_selected=is_selected,
                    is_last_viewed=False,
                    show_technical=show_technical,
                )
                st.button(
                    btn_label,
                    key=f"{key_prefix}_btn_{result_generation}_{rec_index}",
                    type="primary" if is_selected else "secondary",
                    width="stretch",
                    disabled=not has_valid_id,
                    on_click=on_select,
                    args=(rec_index,),
                )
