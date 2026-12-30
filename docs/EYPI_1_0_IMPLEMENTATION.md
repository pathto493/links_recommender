# Eagles Wing ML 1.0 — EYPI Implementation Guide

Embedded YouTube Playback Integration (EYPI 1.0.0–1.0.9) adds in-app YouTube viewing to the Eagles Wing ML Recommendation Lab while preserving all existing discovery, ML ranking, REST API, and Midnight Gold UI capabilities.

## Architecture Summary

- **Single shared player**: Uses Streamlit's native `st.video()` YouTube embed support (`ui_components/player.py`). Zero players render before selection, and at most one active player renders at any time.
- **Centralized URL validation**: Pure Python standard-library validation and normalization in `youtube_utils.py` (no Streamlit or ML imports; no network calls). Shared across the UI (`ui_components/constants.py`, `ui_components/playback_state.py`, `ui_components/player.py`, `ui_components/cards.py`) and offline index builder (`build_index.py`).
- **Session-only playback state**: Namespaced `eypi_*` keys in `st.session_state` managed via pure transition helpers in `ui_components/playback_state.py`. No database, no disk persistence, and no logging of user reflections or manual URLs.
- **Two complementary workflows**:
  - **Discover** (default): Enter reflection -> generate recommendations -> click **▶ Watch Here** -> watch in the shared **Now Playing** panel -> navigate with **Previous / Next** without losing results or rerunning ML inference.
  - **Watch by Link**: Paste any supported YouTube video URL -> validate and normalize -> click **Load Video** -> watch in the same shared **Now Playing** panel while Discover results and reflection remain preserved.

## Reuse Matrix (1.0.0 Audit)

| Existing Capability | Existing File | Reuse Decision | Enhancement Made | Regression Risk |
| --- | --- | --- | --- | --- |
| YouTube ID regex & URL helpers | `ui_components/constants.py` | Consolidate | Delegated to `youtube_utils.py`; guarded invalid IDs against homepage fallback | Low |
| Offline YouTube URL extraction | `build_index.py` | Consolidate | `youtube_id()` now delegates to `youtube_utils.extract_youtube_video_id()` | Low |
| Midnight Gold dark theme tokens | `ui_components/theme.py` | Reuse & extend | Added scoped `.st-key-eypi_*` and `.ew-player-*` / `.ew-selected-*` rules | Low |
| Recommendation cards & Share popover | `ui_components/cards.py` | Reuse & enhance | Added `▶ Watch Here`, selected-card highlight, jump-to-player anchor, secondary `Open on YouTube ↗`, invalid-ID guard | Low |
| Reflection composer & Clear action | `ui_components/composer.py` | Reuse & enhance | Preserved draft across view switches; Clear Reflection closes recommendation-sourced player only | Low |
| Standard/Technical mode & Diagnostics | `ui_components/header.py`, `diagnostics.py` | Preserve | Unchanged; playback identity persists across mode switches | Minimal |
| ML engine & REST endpoints | `engine.py`, `server.py`, `api.py` | Preserve | Unchanged; playback never invokes `recommend_with_metrics` | Minimal |

## Component Responsibilities

- `youtube_utils.py`: `is_valid_youtube_id`, `validate_youtube_url`, `extract_youtube_video_id`, `youtube_watch_url`, `youtube_thumbnail_url`, `normalize_youtube_url`.
- `ui_components/playback_state.py`: Pure state transition functions (`init_playback_state`, `select_recommendation`, `load_manual_url`, `get_navigation_bounds`, `navigate_previous`, `navigate_next`, `close_player`, `clear_manual_link`, `on_recommendations_updated`, `on_reflection_cleared`, `reconcile_active_selection`, `set_active_view`).
- `ui_components/player.py`: Shared `render_now_playing_panel()` (with `_render_video_surface()` isolation point) and `render_watch_by_link_panel()`.
- `ui_components/cards.py`: 3-column desktop / stacked mobile recommendation cards with `▶ Watch Here`, `Selected` visual + text badge, `Jump to player ↑`, `Share` popover, and secondary `Open on YouTube ↗`.
- `ui_components/composer.py`: Preserves reflection text across `Discover` / `Watch by Link` switches via `eypi_reflection_draft` and clears recommendation playback on `Clear`.
- `ui.py`: Orchestrates `Discover` / `Watch by Link` view selection, shared `Now Playing` placement, recommendation refresh invalidation, and `Standard` / `Technical` modes.

## URL Normalization Policy

- **Accepted hosts**: `youtube.com`, `www.youtube.com`, `m.youtube.com`, `music.youtube.com`, `youtu.be`, `www.youtu.be` (case-insensitive).
- **Accepted paths**: `/watch?v=ID`, `/shorts/ID`, `/live/ID`, `/embed/ID`, and `youtu.be/ID`.
- **Video ID rule**: Exact 11 ASCII characters matching `[A-Za-z0-9_-]{11}`.
- **Normalization**: Outputs `https://www.youtube.com/watch?v=<VIDEO_ID>`. Sharing parameters (`si`, `feature`), timestamps (`t`, `start`), and playlist parameters (`list`, `index`) are tolerated on valid video URLs and discarded during normalization.
- **Rejected inputs**: Empty/whitespace, length > 2,048, raw HTML/iframe markup, non-HTTP(S) schemes (`javascript:`, `data:`, `file:`), URL credentials, explicit ports, unsupported or lookalike domains (`youtube.com.example.com`), playlist-only/channel-only/search URLs, conflicting video IDs, and non-ASCII lookalike IDs.

## Playback State Transitions

| Action | Active Video | Source | Index | Discover Results & Reflection |
| --- | --- | --- | --- | --- |
| Select recommendation | Set to selected item | `recommendation` | `rec_index` | Preserved (no ML rerun) |
| Load valid manual URL | Set to `YouTube Video` | `manual` | `None` | Preserved (no ML rerun) |
| Load invalid manual URL | Unchanged | Unchanged | Unchanged | Preserved; inline error shown |
| Previous / Next | Moves to prev/next valid item (no wraparound) | `recommendation` | Updated | Preserved (no ML rerun) |
| Close Player | Cleared (`None`) | `None` | `None` | Preserved |
| Clear Link | Cleared only if `manual` | Cleared if `manual` | Unchanged if `recommendation` | Preserved |
| Clear Reflection | Cleared only if `recommendation` | Cleared if `recommendation` | Cleared | Cleared (manual link/player preserved) |
| New Search / Empty / Error | Cleared only if `recommendation` | Cleared if `recommendation` | Cleared | Replaced; generation incremented |
| View / Mode Switch | Preserved | Preserved | Preserved | Preserved |

## Future Extension Points (v1.1+)

- **v1.1 Official YouTube IFrame Player API**: Swap `_render_video_surface(watch_url, title)` in `ui_components/player.py` without changing `ui.py`, `cards.py`, or `playback_state.py`.
- **v1.2+ Playback Events & Queueing**: Extend `EYPI_ACTIVE_VIDEO` metadata and `playback_state.py` helpers while keeping the `eypi_*` session namespace intact.
