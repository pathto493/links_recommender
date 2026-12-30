# Eagles Wing ML 1.1 — MFVDEX Qualification Note

## Scope & Environment

- **Branch**: `feature/eagles-wing-ml-1.1-mfvdex` (branched from local `main` at `48f8954`)
- **Worktree**: `/Users/timtheman/programming/personal_page/eagles-wing-ml-starter-mfvdex`
- **Runtime**: macOS Apple Silicon, Python `3.12.13` (`.venv/bin/python`), Streamlit `1.67.0`
- **Guardrails verified**: Zero new dependencies, zero ML engine/index/dataset/REST changes, zero model downloads, original `main` checkout and running app on port `8501` untouched.

## Reuse Matrix (1.1.0)

| Capability | Reused Source | MFVDEX 1.1 Adaptation |
| --- | --- | --- |
| Entry point & REST routes | `server.py`, `engine.py` | Unchanged |
| YouTube validation & canonical URLs | `youtube_utils.py`, `ui_components/constants.py` | Reused as-is for thumbnails, watch URLs, invalid-ID guards |
| Session state & playback transitions | `ui_components/playback_state.py` (`EYPI_*` keys) | Extended with 5 minimal keys (`EYPI_COMPOSER_EXPANDED`, `EYPI_SUBMITTED_QUERY`, `EYPI_SUBMITTED_TOPIC`, `EYPI_TOPICS_EXPANDED`, `EYPI_LAST_BROWSED_INDEX`) and pure helpers |
| Embedded player surface | `ui_components/player.py` (`_render_video_surface`, `st.video`) | Reused single player; added compact header, thumb-reachable nav bar, `@st.dialog` `All N` queue, and up-to-2 Up Next rows |
| Topic presets & helper | `TOPIC_CHIPS`, `apply_topic_to_reflection` | Reused; rendered via `st.container(horizontal=True, wrap=True)` with 4 initial chips + `+6 more` |
| Midnight Gold design tokens | `MIDNIGHT_GOLD_TOKENS` in `ui_components/theme.py` | Reused palette; added scoped responsive CSS for toolbar clearance, compact mobile header, 96×60 rows, 2-col tablet, 3-col desktop |
| Diagnostics & Technical mode | `ui_components/diagnostics.py` | Reused; mode control & privacy/title-only disclosures moved into accessible `Settings` popover |

## State Transitions (Discover / Results / Watch)

1. **Discover (Composer)**: Default initial state (`EYPI_COMPOSER_EXPANDED = True`, 0 video embeds). Selecting topics, examples, count presets (`3 / 6 / 10`), or settings never triggers ML inference.
2. **Results (Collapsed Summary + Ranked List)**: Explicit **Find messages** submit runs `recommend_with_metrics` once via `on_click` callback (avoiding double reruns), records `EYPI_SUBMITTED_TOPIC` only for pure topic matches (never echoing private free text), and sets `EYPI_COMPOSER_EXPANDED = False`.
   - **Edit search** expands the composer with preserved draft/topics/count while keeping `last_result` intact; **Cancel** collapses back without running ML or relabelling results.
3. **Watch (Focused Viewing)**: Selecting any valid row sets `EYPI_ACTIVE_VIDEO`, `EYPI_ACTIVE_INDEX`, and `EYPI_LAST_BROWSED_INDEX`, mounting the single `st.video()` Watch panel directly below the compact header (with the tall composer and full list out of the way).
   - **Previous / Next**: Steps through valid recommendation indices (skips invalid IDs, never wraps, disables at bounds, 0 ML calls).
   - **All N**: Opens `@st.dialog` showing all ranked messages with the active item marked `Selected`; selecting another valid row updates Watch and closes the dialog; dismissing preserves selection.
   - **Close**: Clears `EYPI_ACTIVE_VIDEO` / `EYPI_ACTIVE_INDEX` (0 embeds), preserves `EYPI_LAST_BROWSED_INDEX` for the **Resume #N** affordance and `Last viewed` cue, and returns to Results (or Watch by Link for manual links).
4. **Watch by Link**: Independent workflow; manual videos never display recommendation controls (`Previous`, `Next`, `All N`, or Up Next).

## Automated Test Evidence

Commands executed in `/Users/timtheman/programming/personal_page/eagles-wing-ml-starter-mfvdex`:

```bash
/Users/timtheman/programming/personal_page/eagles-wing-ml-starter/.venv/bin/python -m py_compile ui.py ui_components/header.py ui_components/composer.py ui_components/cards.py ui_components/states.py ui_components/player.py ui_components/playback_state.py ui_components/theme.py
git diff --check
/Users/timtheman/programming/personal_page/eagles-wing-ml-starter/.venv/bin/python -m unittest discover -s tests -v
```

- **Total tests**: `109` (`109` passed, `0` failed, `0` skipped) — includes all `97` existing tests plus `12` new MFVDEX pure-state and `AppTest` journey tests (`tests/test_mfvdex.py`).
- **Single-player & zero extra ML inference**: Verified via `MagicMock` instrumentation (`call_count == 1` across `Faith → 6 results → #5 → Next → Previous → All 6 → #2 → Close → Edit search → Cancel`, mode switches, and Watch by Link).

## Browser, Playback & Physical Device Status

| Check | Status | Notes |
| --- | --- | --- |
| Temporary preview server (`127.0.0.1:8511`, `HF_HUB_OFFLINE=1`) | **PASS** | Started cleanly from feature worktree; terminated and port `8511` verified free. Port `8501` untouched. |
| Live Chrome DevTools viewport & journey checks (`400×787`, `390×844`, `360×800`, `320×568`, `768×1024`, `1440×900`) | **BLOCKED** | Browser subagent `execute_url` permission prompt for `http://127.0.0.1:8511` timed out after 60s waiting for user approval. |
| Real YouTube audio/video playback (up to 2 public videos) | **NOT RUN** | Requires approved interactive browser session with YouTube network access. |
| Physical iPhone Safari qualification | **PENDING / NOT RUN** | Requires authorized physical iPhone on an approved reachable environment. |

## Known Limitations

- Streamlit does not provide built-in pixel-level scroll position restoration across conditional view swaps; MFVDEX preserves `EYPI_LAST_BROWSED_INDEX` and provides both a **Resume #N** button in the summary bar and a `Last viewed` indicator on the previously viewed row.
- `st.video()` YouTube embeds do not expose playback/pause/completion/timestamp events; playback timestamps may reset on full reruns, while selected video identity is preserved.
- Mobile one-handed ergonomics, exact row heights, and toolbar clearance require visual acceptance on a live browser / physical iPhone.

## Operator One-Handed iPhone Acceptance Checklist

- [ ] Launch the feature preview on port `8511` (leaving port `8501` untouched) and open in mobile Safari or Chrome DevTools (`400×787` and `390×844`).
- [ ] Verify the Streamlit toolbar/Deploy button does not overlap the compact Eagles Wing header and there is zero horizontal page scroll.
- [ ] Confirm **What's on your heart?**, 4 topic chips (`Grace`, `Faith`, `Healing`, `Peace`), `+6 more`, `3 / 6 / 10`, and gold **Find messages** fit in the first viewport.
- [ ] Tap **Faith** → tap **Find messages** → confirm summary shows `6 messages on Faith` with 4–6 compact rows visible.
- [ ] Tap `⋯` on row #1 → verify Share copyable link and **Open on YouTube ↗** open without selecting the video.
- [ ] Tap row **#5** → confirm the embedded player appears immediately at the top without scrolling back up.
- [ ] Tap **Next →** (`6 of 6`, Next disabled), **← Previous** (`5 of 6`), then **All 6** → pick **#2** → verify playback switches and **Open on YouTube ↗** works.
- [ ] Tap **Close** → verify player is removed, **Resume #2** appears, then tap **Edit search** → confirm original Faith reflection is intact; test **Cancel**.
- [ ] Switch to **Watch by Link**, load a valid YouTube link, verify no recommendation controls appear, and test **Clear Link**.
- [ ] Verify portrait/landscape rotation, keyboard open/close, fullscreen return, and desktop (`1440px`) 3-column layout parity.
