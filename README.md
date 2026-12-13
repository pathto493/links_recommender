# Eagles Wing ML Recommendation Lab

A lightweight, database-free Python and Streamlit video discovery application powered by precomputed multilingual sentence embeddings (`paraphrase-multilingual-MiniLM-L12-v2`) and cosine similarity retrieval. It does **not** modify the separate Eagles Wing React application.

## Features (UDSE 1.0)

- **Unified Design System**: Deep navy and muted gold visual identity, warm light surfaces, accessible contrast, and responsive desktop and mobile layouts using Streamlit-native components with maintainable CSS (`ui_components/theme.py` + `.streamlit/config.toml`).
- **Reflection & Discovery Composer**: Welcoming reflection textarea with live 2,000-character counter, 10 quick-select spiritual topic chips (assist input without auto-submitting), example reflection prompts, and compact `3 / 6 / 10` suggestion presets.
- **Recommendation Result Cards**: Responsive cards displaying YouTube thumbnails with safe fallback, rank badge, video title, honest title-based match context, `Watch on YouTube` link, and a `Share` copy-link popover.
- **Standard & Technical Modes**:
  - *Standard Mode*: Clean spiritual discovery experience with minimal technical clutter.
  - *Technical Mode*: Raw cosine similarity scores (never displayed as accuracy percentages) plus a live **ML Runtime Diagnostics** panel showing dynamically read model identity, catalog version, indexed video count, embedding dimensions, retrieval algorithm, runtime device, cold-start vs warm query latency, and artifact readiness (reporting `Not Recorded` for unrecorded build metadata).
- **Privacy by Design**: User reflections are processed in memory and are never persisted or logged.

## Architecture

- `engine.py` — Lazy-loaded `SentenceTransformer` CPU inference, cosine similarity ranking, non-loading artifact inspection (`inspect_artifacts`), and cold/warm latency metrics (`recommend_with_metrics`).
- `server.py` — Streamlit `st.App` entrypoint exposing backward-compatible REST routes (`GET /health`, `GET /ready`, `POST /recommend`).
- `api.py` — Standalone FastAPI adapter with strict validation, streaming size limits, and rate limiting.
- `ui.py` & `ui_components/` — Modular presentation layer (`theme.py`, `constants.py`, `header.py`, `composer.py`, `cards.py`, `states.py`, `diagnostics.py`).
- `build_index.py` — Offline index builder (CPU or Apple M4 MPS) generating `artifacts/manifest.json`, `artifacts/catalog.json`, and `artifacts/embeddings.npy`.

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
