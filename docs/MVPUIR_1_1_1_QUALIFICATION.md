# Eagles Wing ML 1.1.1 — MVPUIR Qualification Report

## Coordinates & Environment

- **Feature branch**: `feature/eagles-wing-ml-1.1-mfvdex` (continuing from `7d70d22`)
- **Feature worktree**: `/Users/timtheman/programming/personal_page/eagles-wing-ml-starter-mfvdex`
- **Canonical `main`**: `48f8954` (untouched; port `8501` PID `4277` untouched)
- **Runtime**: macOS Apple Silicon, Python `3.12.13` (`.venv/bin/python`), Streamlit `1.67.0`

## Automated Test Results

```bash
cd /Users/timtheman/programming/personal_page/eagles-wing-ml-starter-mfvdex
/Users/timtheman/programming/personal_page/eagles-wing-ml-starter/.venv/bin/python -m py_compile \
  ui.py ui_components/header.py ui_components/composer.py ui_components/cards.py \
  ui_components/states.py ui_components/player.py ui_components/playback_state.py \
  ui_components/diagnostics.py ui_components/theme.py tests/test_mfvdex.py tests/test_mvpuir.py
git diff --check
/Users/timtheman/programming/personal_page/eagles-wing-ml-starter/.venv/bin/python -m unittest discover -s tests -v
```

- **Baseline before MVPUIR**: `109` passed (`0` failed, `0` skipped)
- **New MVPUIR tests (`tests/test_mvpuir.py`)**: `7` test methods covering all 36 regression assertions (header HTML code-block guard, preview escaping/layout structure, explicit `▶ Watch` CTA, invalid ID disablement, single shared modal & single `st.video` embed, Previous/Next bounds & zero extra ML, integrated `All N` queue open/back/select inside one modal, modal dismissal preserving list/reflection/metrics/`EYPI_LAST_BROWSED_INDEX` and never auto-reopening on unrelated reruns, More → Watch Here, manual Watch by Link modal isolation).
- **Total unique tests**: `116` (`116` passed, `0` failed, `0` skipped) in `2.424s`.

## Browser Visual, Playback & Physical iPhone Status

| Check | Status | Notes |
| --- | --- | --- |
| Live Chrome DevTools viewport checks (`400×905`, `400×787`, `390×844`, `360×800`, `320×568`, `768×1024`, `1440×900`) | **BLOCKED** | `chrome_devtools` MCP server could not connect (`DevToolsActivePort` ENOENT — Chrome remote debugging not enabled on host). Not retried per bounded-testing rules. |
| Real YouTube audio/video playback | **NOT RUN** | Pending operator interactive browser acceptance on `http://127.0.0.1:8511`. |
| Physical iPhone Safari qualification | **PENDING / NOT RUN** | Requires authorized physical iPhone on an approved reachable environment. |

## Known Limitations

- Streamlit's native `st.video()` does not expose playback timestamp or play/pause events; switching to `All N` queue and back inside the modal unmounts/remounts the `st.video` element, which may reset the YouTube playback timestamp while preserving the selected video identity.
- Exact scroll-pixel preservation across modal dismissal is supported by keeping the background recommendation list mounted in place; live browser verification is pending operator inspection. `EYPI_LAST_BROWSED_INDEX`, `Resume #N`, and `Last viewed` provide an explicit fallback.
- Visual pixel measurements at `400×905` and other viewports are not verified until Chrome remote debugging or direct operator visual acceptance is performed.

## Operator Acceptance Checklist

- [ ] Open `http://127.0.0.1:8511` at ~400px mobile width (and desktop `1440px`).
- [ ] Confirm zero raw HTML in header, compact `Eagles Wing` wordmark, and no Deploy button overlap.
- [ ] Tap **Grace** → **Find messages** (6) → verify `6 messages on Grace` / `Matched by video title`, zero thumbnail/title overlap, and explicit champagne-gold **▶ Watch** buttons on all rows.
- [ ] Tap `⋯` on row #1 → confirm compact menu (Watch Here, collapsed Share / Copy link, subtle Open on YouTube) without selecting the video.
- [ ] Tap **▶ Watch** on row #2 → confirm centered Midnight Gold modal opens with YouTube player, full title, **← Previous** / **2 of 6** / **Next →**, **All 6**, **Share**, **Open on YouTube ↗**, and **X**.
- [ ] Test **Next →**, **← Previous**, **All 6** → pick **#5** inside the same modal, then press **X** → confirm modal closes, audio stops, list & browsing position remain, and **Resume #5** appears.
- [ ] Test **Watch by Link** with a valid YouTube URL → confirm shared modal opens without recommendation controls, and **Close** / **Clear Link** work cleanly.
