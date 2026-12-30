# Eagles Wing ML Recommendation Lab

A lightweight, database-free Python and Streamlit video discovery application powered by precomputed multilingual sentence embeddings (`paraphrase-multilingual-MiniLM-L12-v2`) and cosine similarity retrieval. It does **not** modify the separate Eagles Wing React application.

## Features (UDSE 1.0 & EYPI 1.0)

- **Unified Design System**: Deep navy and champagne-gold Midnight Gold visual identity, accessible contrast, and responsive desktop and mobile layouts using Streamlit-native components with scoped CSS (`ui_components/theme.py` + `.streamlit/config.toml`).
- **Discover & Watch Here (Embedded YouTube Playback)**: Enter a reflection, generate recommendations (`3 / 6 / 10`), and click **▶ Watch Here** on any card to watch directly inside a single shared **Now Playing** panel powered by Streamlit's native `st.video()` YouTube embed—without losing your reflection or recommendation list and without rerunning ML inference.
- **Previous & Next Navigation**: Step forward and backward through the current recommendation ranking directly from the **Now Playing** panel (no wraparound, skips invalid IDs safely, preserves ranking and scores).
- **Watch by Link**: Switch to the **Watch by Link** workflow to paste a valid YouTube video URL (`youtube.com/watch?v=...`, `m.youtube.com`, `music.youtube.com`, `youtu.be/...`, `/shorts/...`, `/live/...`, `/embed/...`), validate and normalize it locally without network calls, and watch it in the shared player while keeping your Discover reflection and recommendations preserved.
- **Clear & Close Controls**: **Close** removes the active player while preserving results and reflection; **Clear Link** clears the manual URL input/error and closes only a manually sourced player; **Clear** in Discover clears the reflection, results, and any recommendation-sourced player while preserving unrelated manual input/playback.
- **External Fallback & Honest Limitations**: Every valid video retains **Share** and **Open on YouTube ↗** actions. Native YouTube embedding requires internet access and cannot programmatically detect owner/region/age embed restrictions inside the iframe. Timestamps and playlist parameters in pasted links are ignored during normalization.
- **Reflection & Discovery Composer**: Welcoming reflection textarea with live 2,000-character counter, 10 quick-select spiritual topic chips (assist input without auto-submitting), example reflection prompts, and compact `3 / 6 / 10` suggestion presets.
- **Standard & Technical Modes**:
  - *Standard Mode*: Clean spiritual discovery and viewing experience with minimal technical clutter.
  - *Technical Mode*: Raw cosine similarity scores (never displayed as accuracy percentages) plus a live **ML Runtime Diagnostics** panel showing dynamically read model identity, catalog version, indexed video count, embedding dimensions, retrieval algorithm, runtime device, cold-start vs warm query latency, and artifact readiness (reporting `Not Recorded` for unrecorded build metadata).
- **Privacy by Design**: User reflections, manually pasted URLs, and playback selections remain in session memory only and are never persisted to disk or logged.

## Architecture

- `engine.py` — Lazy-loaded `SentenceTransformer` CPU inference, cosine similarity ranking, non-loading artifact inspection (`inspect_artifacts`), and cold/warm latency metrics (`recommend_with_metrics`).
- `youtube_utils.py` — Pure standard-library YouTube video ID validation and URL normalization shared by the UI and offline index builder.
- `server.py` — Streamlit `st.App` entrypoint exposing backward-compatible REST routes (`GET /health`, `GET /ready`, `POST /recommend`).
- `api.py` — Standalone FastAPI adapter with strict validation, streaming size limits, and rate limiting.
- `ui.py` & `ui_components/` — Modular presentation layer (`theme.py`, `constants.py`, `header.py`, `composer.py`, `cards.py`, `playback_state.py`, `player.py`, `states.py`, `diagnostics.py`).
- `build_index.py` — Offline index builder (CPU or Apple M4 MPS) generating `artifacts/manifest.json`, `artifacts/catalog.json`, and `artifacts/embeddings.npy`.
- `docs/EYPI_1_0_IMPLEMENTATION.md` & `docs/EYPI_1_0_QUALIFICATION.md` — EYPI 1.0 architecture, state-transition reference, and bounded qualification report.

## Local Setup & Runtime (macOS)

```bash
cd eagles-wing-ml-starter
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
streamlit run server.py
```

Or use the included launcher script:

```bash
./start.zsh
```

Browse `http://localhost:8501` and verify the HTTP endpoints:

```bash
curl -s http://localhost:8501/health
curl -s http://localhost:8501/ready
curl -s -X POST http://localhost:8501/recommend \
  -H 'Content-Type: application/json' \
  -d '{"text":"I am discouraged about my future","top_k":3}'
```

### Rebuilding the Index (Optional)

Only rebuild when updating the source catalog CSV:

```bash
python build_index.py --csv "YoutubeLinksWithInfo - Sheet1.csv" --device cpu
```

`--device mps` is optional on Apple Silicon after confirming `torch.backends.mps.is_available()`.

## Automated Testing

Run the full offline unit test suite (no model download required):

```bash
.venv/bin/python -m unittest discover -s tests -v
```

Tests cover:
- `tests/test_youtube_utils.py` — 31 unit tests for YouTube video ID and URL validation, canonical normalization, security rejections, and zero Streamlit/ML import isolation.
- `tests/test_playback_state.py` — Playback state transitions, Previous/Next bounds, invalid-ID skipping, duplicate-ID positional identity, and Clear/New-Search/view-switch isolation.
- `tests/test_playback_integration.py` — Headless Streamlit `AppTest` verification of Discover, Watch Here, single-player enforcement, navigation, Close, Watch by Link, and zero extra ML calls.
- `tests/test_api.py` — FastAPI `/health`, `/ready`, `/recommend`, validation, size limits, rate limiting, and CORS.
- `tests/test_udse.py` — Artifact inspection without model initialization, latency metrics, ranking parity, `server.py` route compatibility, topic chip helpers, thumbnail fallback, Standard/Technical card rendering, and dynamic diagnostics.
- `tests/test_context_exporter.py` — Safe context export rules.

## Deployment Notes

1. Commit `server.py`, `ui.py`, `ui_components/`, `.streamlit/config.toml`, `engine.py`, `requirements.txt`, and all three `artifacts/` files. Never commit `.venv/` or private reflection text.
2. Deploy entrypoint `server.py` in Streamlit Community Cloud (or serve `api.py` via Uvicorn/FastAPI for dedicated REST hosting).
3. Set `EAGLES_WING_ORIGIN` to the exact frontend HTTPS origin when configuring CORS.
4. **Model note**: `build_index.py` computes embeddings with a pretrained model; it does not fine-tune weights.
5. **Catalog note**: Recommendations are matched semantically against indexed **video titles only** (transcripts are not indexed).
6. **Security note**: The Streamlit custom route has no built-in authentication or rate limiter; use `api.py` or an edge gateway with abuse controls for broader public exposure.
