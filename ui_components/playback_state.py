"""Session-only playback state management for Eagles Wing ML EYPI 1.0.

All transition helpers accept any MutableMapping (such as st.session_state or a
plain dict in unit tests) and do not depend on Streamlit or the ML engine.
"""
from __future__ import annotations

from collections.abc import MutableMapping, Sequence
from typing import Any

from youtube_utils import (
    YouTubeURLValidationResult,
    is_valid_youtube_id,
    validate_youtube_url,
    youtube_watch_url,
)

# Namespaced session-state keys
EYPI_ACTIVE_VIDEO = "eypi_active_video"
EYPI_SOURCE = "eypi_source"
EYPI_ACTIVE_INDEX = "eypi_active_index"
EYPI_RESULT_GENERATION = "eypi_result_generation"
EYPI_LINK_INPUT = "eypi_link_input"
EYPI_LINK_ERROR = "eypi_link_error"
EYPI_VIEW = "eypi_view"
EYPI_REFLECTION_DRAFT = "eypi_reflection_draft"

# MFVDEX 1.1 & MVPUIR 1.1.1 minimal per-session navigation & modal keys
EYPI_COMPOSER_EXPANDED = "eypi_composer_expanded"
EYPI_SUBMITTED_QUERY = "eypi_submitted_query"
EYPI_SUBMITTED_TOPIC = "eypi_submitted_topic"
EYPI_TOPICS_EXPANDED = "eypi_topics_expanded"
EYPI_LAST_BROWSED_INDEX = "eypi_last_browsed_index"
EYPI_MODAL_VIEW = "eypi_modal_view"

# Modal internal views (single shared st.dialog)
MODAL_VIEW_PLAYER = "player"
MODAL_VIEW_QUEUE = "queue"
MODAL_VIEW_OPTIONS: tuple[str, str] = (MODAL_VIEW_PLAYER, MODAL_VIEW_QUEUE)

# Playback sources
SOURCE_RECOMMENDATION = "recommendation"
SOURCE_MANUAL = "manual"

# Application workflow views (distinct from Standard/Technical modes)
VIEW_DISCOVER = "Discover"
VIEW_WATCH_BY_LINK = "Watch by Link"
VIEW_OPTIONS: tuple[str, str] = (VIEW_DISCOVER, VIEW_WATCH_BY_LINK)

MANUAL_DEFAULT_TITLE = "YouTube Video"


def init_playback_state(state: MutableMapping[str, Any]) -> None:
    """Initialize all EYPI and MFVDEX session-state keys idempotently."""
    if EYPI_ACTIVE_VIDEO not in state:
        state[EYPI_ACTIVE_VIDEO] = None
    if EYPI_SOURCE not in state:
        state[EYPI_SOURCE] = None
    if EYPI_ACTIVE_INDEX not in state:
        state[EYPI_ACTIVE_INDEX] = None
    if EYPI_RESULT_GENERATION not in state:
        state[EYPI_RESULT_GENERATION] = 0
    if EYPI_LINK_INPUT not in state:
        state[EYPI_LINK_INPUT] = ""
    if EYPI_LINK_ERROR not in state:
        state[EYPI_LINK_ERROR] = None
    if EYPI_VIEW not in state or state[EYPI_VIEW] not in VIEW_OPTIONS:
        state[EYPI_VIEW] = VIEW_DISCOVER
    if EYPI_REFLECTION_DRAFT not in state:
        state[EYPI_REFLECTION_DRAFT] = ""
    if EYPI_COMPOSER_EXPANDED not in state:
        state[EYPI_COMPOSER_EXPANDED] = True
    if EYPI_SUBMITTED_QUERY not in state:
        state[EYPI_SUBMITTED_QUERY] = ""
    if EYPI_SUBMITTED_TOPIC not in state:
        state[EYPI_SUBMITTED_TOPIC] = None
    if EYPI_TOPICS_EXPANDED not in state:
        state[EYPI_TOPICS_EXPANDED] = False
    if EYPI_LAST_BROWSED_INDEX not in state:
        state[EYPI_LAST_BROWSED_INDEX] = None
    if EYPI_MODAL_VIEW not in state or state[EYPI_MODAL_VIEW] not in MODAL_VIEW_OPTIONS:
        state[EYPI_MODAL_VIEW] = MODAL_VIEW_PLAYER


def detect_submitted_topic(
    submitted_text: str | None,
    topic_chips: Sequence[tuple[str, str]],
) -> str | None:
    """Return a matching topic label only when the submitted query is a pure topic selection.

    Returns None for arbitrary free-text reflections so private reflections are never
    displayed in headings, URLs, or summaries.
    """
    cleaned = (submitted_text or "").strip().lower()
    if not cleaned:
        return None
    for topic, starter in topic_chips:
        if cleaned == topic.strip().lower() or cleaned == starter.strip().lower():
            return topic
    return None


def on_search_succeeded(
    state: MutableMapping[str, Any],
    submitted_text: str,
    topic_chips: Sequence[tuple[str, str]],
    has_results: bool,
) -> None:
    """Record submitted query metadata and collapse composer when results exist."""
    init_playback_state(state)
    state[EYPI_SUBMITTED_QUERY] = (submitted_text or "").strip()
    state[EYPI_SUBMITTED_TOPIC] = detect_submitted_topic(submitted_text, topic_chips)
    state[EYPI_COMPOSER_EXPANDED] = not has_results
    state[EYPI_LAST_BROWSED_INDEX] = None


def open_edit_search(state: MutableMapping[str, Any]) -> None:
    """Expand the composer to edit the reflection while keeping prior results intact."""
    init_playback_state(state)
    state[EYPI_COMPOSER_EXPANDED] = True


def cancel_edit_search(state: MutableMapping[str, Any], has_results: bool) -> None:
    """Return to existing results without running a new search or relabelling results."""
    init_playback_state(state)
    if has_results:
        state[EYPI_COMPOSER_EXPANDED] = False


def toggle_topics_expanded(state: MutableMapping[str, Any]) -> bool:
    """Toggle inline expansion of the secondary spiritual topic chips."""
    init_playback_state(state)
    updated = not bool(state.get(EYPI_TOPICS_EXPANDED, False))
    state[EYPI_TOPICS_EXPANDED] = updated
    return updated


def get_up_next_indices(
    recommendations: Sequence[dict[str, Any]] | None,
    active_index: int | None,
    limit: int = 2,
) -> list[int]:
    """Return up to `limit` other valid recommendation indices for quick switching in Watch."""
    valid = get_valid_recommendation_indices(recommendations)
    if not valid or limit <= 0:
        return []
    if active_index is None:
        return valid[:limit]
    after = [idx for idx in valid if idx > active_index]
    before = [idx for idx in valid if idx < active_index]
    # Prefer upcoming items first, then fall back to the nearest earlier items.
    ordered = after + list(reversed(before))
    return ordered[:limit]


def set_active_view(state: MutableMapping[str, Any], view: str | None) -> str:
    """Switch between Discover and Watch by Link while preserving session state."""
    init_playback_state(state)
    resolved = view if view in VIEW_OPTIONS else VIEW_DISCOVER
    state[EYPI_VIEW] = resolved
    return resolved


def get_valid_recommendation_indices(
    recommendations: Sequence[dict[str, Any]] | None,
) -> list[int]:
    """Return 0-based indices of recommendations that have a valid YouTube video ID."""
    if not recommendations:
        return []
    valid: list[int] = []
    for idx, item in enumerate(recommendations):
        if isinstance(item, dict) and is_valid_youtube_id(item.get("video_id")):
            valid.append(idx)
    return valid


def close_player(state: MutableMapping[str, Any]) -> None:
    """Clear active video selection without disturbing recommendations or reflection."""
    init_playback_state(state)
    state[EYPI_ACTIVE_VIDEO] = None
    state[EYPI_SOURCE] = None
    state[EYPI_ACTIVE_INDEX] = None
    state[EYPI_MODAL_VIEW] = MODAL_VIEW_PLAYER


def dismiss_video_modal(state: MutableMapping[str, Any]) -> None:
    """Authoritative modal dismissal handler.

    Clears active playback state and resets modal subview to player while
    preserving last-browsed rank, recommendations, reflection, and metrics.
    """
    close_player(state)


def set_modal_view(state: MutableMapping[str, Any], modal_view: str) -> str:
    """Switch internal view of the single shared video modal (player vs queue)."""
    init_playback_state(state)
    resolved = modal_view if modal_view in MODAL_VIEW_OPTIONS else MODAL_VIEW_PLAYER
    state[EYPI_MODAL_VIEW] = resolved
    return resolved


def open_modal_queue(state: MutableMapping[str, Any]) -> str:
    """Open the recommendation queue inside the existing shared video modal."""
    return set_modal_view(state, MODAL_VIEW_QUEUE)


def return_to_modal_player(state: MutableMapping[str, Any]) -> str:
    """Return from the queue view to the active player inside the same modal."""
    return set_modal_view(state, MODAL_VIEW_PLAYER)


def select_recommendation(
    state: MutableMapping[str, Any],
    recommendations: Sequence[dict[str, Any]] | None,
    index: int,
) -> bool:
    """Select a recommendation by its positional index in the current result list."""
    init_playback_state(state)
    if not recommendations or not isinstance(index, int) or isinstance(index, bool):
        return False
    if index < 0 or index >= len(recommendations):
        return False

    item = recommendations[index]
    if not isinstance(item, dict):
        return False

    video_id = item.get("video_id")
    if not is_valid_youtube_id(video_id):
        return False

    assert isinstance(video_id, str)
    raw_title = str(item.get("title") or "").strip()
    title = raw_title if raw_title else "Untitled video"
    raw_channel = str(item.get("channel") or item.get("channel_name") or "").strip()
    channel = raw_channel if raw_channel else None

    state[EYPI_ACTIVE_VIDEO] = {
        "video_id": video_id,
        "title": title,
        "watch_url": youtube_watch_url(video_id),
        "source": SOURCE_RECOMMENDATION,
        "rank": index + 1,
        "total_count": len(recommendations),
        "channel": channel,
    }
    state[EYPI_SOURCE] = SOURCE_RECOMMENDATION
    state[EYPI_ACTIVE_INDEX] = index
    state[EYPI_LAST_BROWSED_INDEX] = index
    state[EYPI_MODAL_VIEW] = MODAL_VIEW_PLAYER
    return True


def load_manual_url(
    state: MutableMapping[str, Any],
    raw_url: str | None,
) -> YouTubeURLValidationResult:
    """Validate and load a manually entered YouTube video URL into the shared player.

    On invalid input, stores an inline error message and preserves any existing
    valid video selection.
    """
    init_playback_state(state)
    state[EYPI_LINK_INPUT] = raw_url if isinstance(raw_url, str) else ""

    result = validate_youtube_url(raw_url)
    if not result.ok or not result.video_id or not result.canonical_url:
        state[EYPI_LINK_ERROR] = result.error_message
        return result

    state[EYPI_ACTIVE_VIDEO] = {
        "video_id": result.video_id,
        "title": MANUAL_DEFAULT_TITLE,
        "watch_url": result.canonical_url,
        "source": SOURCE_MANUAL,
        "rank": None,
        "total_count": None,
        "channel": None,
    }
    state[EYPI_SOURCE] = SOURCE_MANUAL
    state[EYPI_ACTIVE_INDEX] = None
    state[EYPI_LINK_ERROR] = None
    state[EYPI_MODAL_VIEW] = MODAL_VIEW_PLAYER
    return result


def get_navigation_bounds(
    state: MutableMapping[str, Any],
    recommendations: Sequence[dict[str, Any]] | None,
) -> dict[str, Any]:
    """Compute Previous/Next navigation targets for the active recommendation."""
    init_playback_state(state)
    empty = {
        "can_prev": False,
        "can_next": False,
        "prev_index": None,
        "next_index": None,
        "position": None,
        "total": len(recommendations) if recommendations else 0,
    }
    if state.get(EYPI_SOURCE) != SOURCE_RECOMMENDATION or not recommendations:
        return empty

    active_index = state.get(EYPI_ACTIVE_INDEX)
    if not isinstance(active_index, int) or isinstance(active_index, bool):
        return empty
    if active_index < 0 or active_index >= len(recommendations):
        return empty

    valid_indices = get_valid_recommendation_indices(recommendations)
    if not valid_indices:
        return empty

    prev_candidates = [idx for idx in valid_indices if idx < active_index]
    next_candidates = [idx for idx in valid_indices if idx > active_index]

    prev_index = prev_candidates[-1] if prev_candidates else None
    next_index = next_candidates[0] if next_candidates else None

    return {
        "can_prev": prev_index is not None,
        "can_next": next_index is not None,
        "prev_index": prev_index,
        "next_index": next_index,
        "position": active_index + 1,
        "total": len(recommendations),
    }


def navigate_previous(
    state: MutableMapping[str, Any],
    recommendations: Sequence[dict[str, Any]] | None,
) -> bool:
    """Move playback selection to the previous valid recommendation (no wraparound)."""
    bounds = get_navigation_bounds(state, recommendations)
    prev_index = bounds["prev_index"]
    if prev_index is None:
        return False
    return select_recommendation(state, recommendations, prev_index)


def navigate_next(
    state: MutableMapping[str, Any],
    recommendations: Sequence[dict[str, Any]] | None,
) -> bool:
    """Move playback selection to the next valid recommendation (no wraparound)."""
    bounds = get_navigation_bounds(state, recommendations)
    next_index = bounds["next_index"]
    if next_index is None:
        return False
    return select_recommendation(state, recommendations, next_index)


def clear_manual_link(state: MutableMapping[str, Any]) -> None:
    """Clear manual URL input and error; close player only if manually sourced."""
    init_playback_state(state)
    state[EYPI_LINK_INPUT] = ""
    state[EYPI_LINK_ERROR] = None
    if state.get(EYPI_SOURCE) == SOURCE_MANUAL:
        close_player(state)


def on_recommendations_updated(state: MutableMapping[str, Any]) -> None:
    """Invalidate stale recommendation playback when results change, empty, or error.

    Preserves any manually sourced playback selection.
    """
    init_playback_state(state)
    state[EYPI_RESULT_GENERATION] = int(state.get(EYPI_RESULT_GENERATION, 0)) + 1
    state[EYPI_LAST_BROWSED_INDEX] = None
    if state.get(EYPI_SOURCE) == SOURCE_RECOMMENDATION:
        close_player(state)


def on_reflection_cleared(state: MutableMapping[str, Any]) -> None:
    """Clear recommendation-sourced playback when the user clears their reflection.

    Preserves unrelated manual input and manual playback selection.
    """
    init_playback_state(state)
    state[EYPI_REFLECTION_DRAFT] = ""
    state[EYPI_SUBMITTED_QUERY] = ""
    state[EYPI_SUBMITTED_TOPIC] = None
    state[EYPI_COMPOSER_EXPANDED] = True
    state[EYPI_LAST_BROWSED_INDEX] = None
    state[EYPI_RESULT_GENERATION] = int(state.get(EYPI_RESULT_GENERATION, 0)) + 1
    if state.get(EYPI_SOURCE) == SOURCE_RECOMMENDATION:
        close_player(state)


def reconcile_active_selection(
    state: MutableMapping[str, Any],
    recommendations: Sequence[dict[str, Any]] | None,
) -> None:
    """Guard against stale, out-of-range, or invalid active playback references."""
    init_playback_state(state)
    active = state.get(EYPI_ACTIVE_VIDEO)
    source = state.get(EYPI_SOURCE)

    if active is None:
        if source is not None or state.get(EYPI_ACTIVE_INDEX) is not None:
            close_player(state)
        return

    if not isinstance(active, dict) or not is_valid_youtube_id(active.get("video_id")):
        close_player(state)
        return

    if source == SOURCE_RECOMMENDATION:
        active_index = state.get(EYPI_ACTIVE_INDEX)
        if (
            not recommendations
            or not isinstance(active_index, int)
            or isinstance(active_index, bool)
            or active_index < 0
            or active_index >= len(recommendations)
        ):
            close_player(state)
            return
        current_item = recommendations[active_index]
        if (
            not isinstance(current_item, dict)
            or current_item.get("video_id") != active.get("video_id")
        ):
            close_player(state)
            return
    elif source == SOURCE_MANUAL:
        if state.get(EYPI_ACTIVE_INDEX) is not None:
            state[EYPI_ACTIVE_INDEX] = None
    else:
        close_player(state)
