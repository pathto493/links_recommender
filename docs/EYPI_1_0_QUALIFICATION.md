# Eagles Wing ML 1.0 — EYPI Qualification Report

## Test Environment

- **Repository**: `eagles-wing-ml-starter`
- **OS**: macOS (Apple Silicon)
- **Python**: `3.12.13` (`.venv/bin/python`)
- **Streamlit**: `1.67.0`
- **Execution mode**: Bounded offline verification (zero new dependencies, zero ML model downloads, zero index rebuilds)

## Commands Executed

1. Static compilation & diff hygiene:
   ```bash
   .venv/bin/python -m py_compile youtube_utils.py build_index.py ui.py ui_components/constants.py ui_components/playback_state.py ui_components/player.py ui_components/cards.py ui_components/composer.py ui_components/theme.py
   git diff --check
   ```
2. Complete automated unit & Streamlit `AppTest` suite:
   ```bash
   .venv/bin/python -m unittest discover -s tests -v
   ```

## Automated Test Results

- **Total tests executed**: `97`
- **Passed**: `97`
- **Failed**: `0`
- **Skipped**: `0`
- **Total execution time**: `1.49s`

### Breakdown by Suite

| Test Module | Count | Status | Scope |
| --- | --- | --- | --- |
| `tests/test_youtube_utils.py` | 31 | PASS | All 30 URL validation/normalization cases + zero Streamlit/ML import check |
| `tests/test_playback_state.py` | 17 | PASS | All 30 playback state transition requirements (bounds, skipping invalid IDs, duplicate IDs, isolation, clear/new-search rules) |
| `tests/test_playback_integration.py` | 4 | PASS | Headless Streamlit `AppTest`: Discover -> Watch Here -> single `st.video` embed -> Next/Previous -> Technical mode -> Close -> Watch by Link (valid/invalid/Clear Link) -> view switching -> new search invalidation -> invalid recommendation ID guard -> zero extra `recommend_with_metrics` calls |
| `tests/test_udse.py` | 18 | PASS | Existing UDSE 1.0/1.1 regression suite (engine diagnostics, server routes, theme tokens, composer/card rendering, `AppTest` discovery journey) |
| `tests/test_api.py` | 10 | PASS | Existing FastAPI adapter regression suite |
| `tests/test_context_exporter.py` | 17 | PASS | Existing context exporter regression suite |

## Browser & Live Playback Verification

| Check | Status | Notes |
| --- | --- | --- |
| Headless Streamlit `AppTest` `st.video` embed generation | **PASS** | Confirmed canonical watch URL transforms to `https://www.youtube.com/embed/<VIDEO_ID>` with max 1 active video element |
| Live loopback HTTP Agent API & browser responsive smoke test (`1440×900`, `1024×768`, `390×844`, `360×800`) | **BLOCKED (Sandbox)** | Temporary server started cleanly on `127.0.0.1:8765`, but sandbox network policy blocked client loopback connections (`PermissionError: Operation not permitted`). Temporary process was terminated immediately. |
| Real YouTube iframe video playback (up to 2 public videos) | **NOT RUN (Sandbox)** | Requires external internet access to YouTube in an unsandboxed browser; pending operator acceptance. |

## Resource & Runtime Safety

- **Existing app on port 8501**: PID `87011` was detected running and left completely undisturbed (not restarted or stopped).
- **Temporary processes**: Temporary Streamlit server on port `8765` was cleanly terminated; verified no listener remains on port `8765`.
- **ML artifacts / CSV / DB**: Untouched (`artifacts/`, `YoutubeLinksWithInfo - Sheet1.csv`, no database created).
- **Production dependencies**: Zero new packages added to `requirements.txt`.

## Known Limitations

- Streamlit's native `st.video()` YouTube embed does not expose iframe playback events (`play`, `pause`, `ended`, or embed-restriction errors). The UI never fabricates playback status and always provides an **Open on YouTube ↗** fallback.
- Timestamps (`t=`, `start=`) and playlist parameters (`list=`, `index=`) in manually pasted URLs are discarded during normalization to the canonical single-video watch URL.
- Switching views or rerunning Streamlit may reset the embedded player's current playback timestamp, though the selected video identity is preserved.

## Operator Acceptance Checklist

- [ ] Start or refresh Eagles Wing ML in a normal macOS browser with internet access.
- [ ] In **Discover**, submit a reflection, click **▶ Watch Here** on recommendation #2, and confirm real YouTube playback starts when pressing Play.
- [ ] Confirm **Previous** and **Next** step through recommendations without rerunning the ML search, and that boundary buttons disable cleanly.
- [ ] Click **Close** and confirm the player disappears while the reflection and recommendations remain intact.
- [ ] Switch to **Watch by Link**, load a valid YouTube link (including a Shorts or `youtu.be` link), test an invalid URL for inline error handling, and verify **Clear Link**.
- [ ] Verify **Open on YouTube ↗** works as an external fallback.
- [ ] Check mobile widths (`390px` / `360px`) in browser DevTools for zero horizontal scrolling, readable wrapping, and touch-friendly controls.
