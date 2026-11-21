# Eagles Wing ML — Public API Hosting Readiness Report

**Repository:** `pathto493/links_recommender` (`eagles-wing-ml-starter`)  
**Branch:** `main` (base commit `f3a70ad`)  
**Assessment Date:** 2026-11-21  
**Decision:**
- **Streamlit Community Cloud (as public REST API host):** **NO-GO**
- **FastAPI Adapter (`api.py`) on an API-Compatible Host:** **GO** *(pending authorized Git commit/push, host selection, and production `EAGLES_WING_ORIGIN` configuration)*

---

## 1. Executive Summary

Although `server.py` (using Streamlit `st.App` custom Starlette routes) passes local verification (`GET /health` → HTTP 200, `POST /recommend` → HTTP 200 with real MiniLM recommendations), **Streamlit Community Cloud is not a reliable public REST API host**. Its platform edge proxy is built for interactive browser sessions, intercepts unauthenticated direct HTTP requests (including custom `POST` routes) with authentication/wake redirects even when public sharing is enabled, and hibernates idle containers behind an HTML wake-up flow.

To provide a reliable, externally accessible REST API without modifying the ML engine or artifacts, a minimal FastAPI adapter has been implemented in a separate entrypoint (`api.py`) alongside a lean API dependency file (`requirements-api.txt`), a CPU-only `Dockerfile` (`.dockerignore`), and an offline automated test suite (`tests/test_api.py`). All 27 automated tests pass locally in `< 1s` without downloading model weights.

---

## 2. Repository & Git Status Audit

- **Initial Working Tree:** Clean on `main`, synced with `origin/main` at `f3a70ad`.
- **Preserved Core Components (0 lines modified):**
  - `engine.py` — Lazy-loaded `SentenceTransformer` + NumPy cosine similarity engine untouched.
  - `artifacts/manifest.json`, `artifacts/catalog.json`, `artifacts/embeddings.npy` — 1,225 videos, 384-dim `normalized-f32-cosine-v1` embeddings untouched.
  - `build_index.py` — CSV-to-artifact index builder untouched.
  - `server.py`, `ui.py`, `requirements.txt` — Existing Streamlit UI & local lab workflow untouched.
- **Main Eagles Wing React Repository:** Untouched.
- **Git / Cloud Actions:** No commits, pushes, deployments, or paid infrastructure provisioning were executed.

---

## 3. Streamlit Community Cloud Routing & Authentication Analysis

| Behavior | Local (`streamlit run server.py`) | Streamlit Community Cloud (`*.streamlit.app`) |
| :--- | :--- | :--- |
| **HTTP Edge Routing** | Direct connection to local Starlette/Uvicorn ASGI server | Platform-managed reverse proxy designed for browser UI + WebSocket (`/stream`) sessions |
| **Unauthenticated `GET`/`POST` to Custom Routes** | Handled directly by `st.App` routes (`/health`, `/recommend`) | Intercepted by Community Cloud edge/auth gateway; unauthenticated programmatic requests and `POST` requests without browser session context are redirected through authentication flows |
| **Idle Behavior** | Always awake locally | Sleeps after inactivity; returns an HTML wake-up page rather than a JSON API response |
| **CORS Preflight (`OPTIONS`)** | Handled by `CORSMiddleware` | Edge redirects strip/break CORS preflight before requests reach `st.App` middleware |
| **Memory Envelope** | Host RAM | ~1 GB container limit; PyTorch + `paraphrase-multilingual-MiniLM-L12-v2` (~470 MB weights + runtime overhead) risks OOM during cold start |

**Conclusion:** Keep `server.py` / `ui.py` strictly for the interactive Streamlit test lab, and serve the public JSON API from `api.py` on a standard HTTP/ASGI container host.

---

## 4. FastAPI Adapter Implementation (`api.py`)

`api.py` wraps `engine.recommend` directly while preserving the exact response contract and adding production API controls:

1. **Preserved Endpoints & JSON Contract:**
   - `GET /health` → HTTP `200`:
     ```json
     {"status": "ok", "service": "eagles-wing-recommendations"}
     ```
   - `POST /recommend` → HTTP `200`:
     ```json
     {
       "recommendations": [{"video_id": "...", "title": "...", "score": 0.1234}],
       "model_version": "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2",
       "catalog_version": "0f588bf1ab7b6de8",
       "match_basis": "video titles only"
     }
     ```
   - `POST /recommend` is defined as a sync FastAPI route so CPU-bound PyTorch inference executes in FastAPI's worker threadpool without blocking the ASGI event loop for `/health` or `/ready`.
2. **Readiness Check (`GET /ready`):**
   - Validates `artifacts/manifest.json`, `artifacts/catalog.json`, and `artifacts/embeddings.npy` (via `mmap_mode="r"`) for existence, JSON validity, row count, and vector dimensions **without** triggering Hugging Face model weight downloads.
   - Reports `model_loaded` (`true`/`false`) and returns HTTP `200` when valid or HTTP `503` if artifacts are missing/corrupt.
3. **Safe Input Validation:**
   - Strict Pydantic model (`ConfigDict(extra="forbid", strict=True)`): requires `text` (`StrictStr`, 1–2000 non-whitespace characters) and optional `top_k` (`StrictInt`, default `5`, range `1–10`, rejecting booleans/strings/floats and unknown fields).
   - Malformed JSON, non-object JSON, and schema violations return HTTP `400` with `{"error": "..."}` without echoing raw user input or stack traces.
   - OpenAPI/Swagger docs endpoints (`docs_url`, `redoc_url`, `openapi_url`) are disabled by default to minimize public attack surface.
4. **Actual Request-Size Limits (`RequestSizeLimitMiddleware`):**
   - Enforces `MAX_REQUEST_BYTES` (default `8192` bytes) in pure ASGI middleware.
   - Checks `Content-Length` as a fast path **and** counts actual bytes read from the ASGI `receive` stream before invoking FastAPI, closing the `Content-Length` spoofing and chunked-transfer bypass gaps present in `server.py`. Returns HTTP `413 {"error": "request too large"}`.
5. **Rate-Limit Strategy (`SlidingWindowRateLimiter`):**
   - Thread-safe, memory-bounded (`max_keys=10_000`) in-memory sliding-window limiter applied to `POST /recommend` (default `30` requests per `60s` per client IP; configurable via `RATE_LIMIT_REQUESTS` / `RATE_LIMIT_WINDOW_SECONDS`).
   - Returns HTTP `429 {"error": "rate limit exceeded"}` with `Retry-After`, `X-RateLimit-Limit`, and `X-RateLimit-Remaining` headers.
   - Leaves `GET /health` and `GET /ready` unthrottled so platform health probes are never rate-limited.
   - Respects `X-Forwarded-For` only when `TRUST_PROXY_HEADERS=true` (required behind reverse proxies; disabled by default to prevent header spoofing).
   - *Scaling note:* For multi-worker or multi-replica deployments, back rate limiting with Redis or an edge/WAF rate limiter (e.g., Cloudflare).
6. **CORS Configuration:**
   - Explicit allow-list via `EAGLES_WING_ORIGIN` (backward-compatible) and/or comma-separated `EAGLES_WING_ORIGINS`, with `EAGLES_WING_ALLOW_LOCALHOST` (`true` by default for local dev; set `false` in production).
   - Rejects wildcard `*`, strips trailing slashes, sets `allow_credentials=False`, `allow_methods=["GET", "POST", "OPTIONS"]`, `allow_headers=["Content-Type"]`.

---

## 5. Local Verification & Automated Test Results

Executed via `.venv/bin/python -m py_compile ...` and `.venv/bin/python -m unittest discover -s tests -v`:

| Check | Result | Details |
| :--- | :---: | :--- |
| **Syntax Compilation (`py_compile`)** | **PASS** | `api.py`, `engine.py`, `server.py`, `ui.py`, `build_index.py` compiled with 0 errors. |
| **Entrypoint Import Check** | **PASS** | Both `server.app` (Streamlit) and `api.app` (FastAPI) import cleanly. |
| **`tests/test_api.py` (10 tests)** | **PASS** | All 10 tests passed offline without downloading model weights (stub 384-dim encoder injected into `engine.resources` while exercising real artifacts and ranking). |
| **`tests/test_context_exporter.py` (17 tests)** | **PASS** | All 17 existing repository tests continue to pass, including immutability checks on existing code and artifacts. |
| **Total Suite** | **27 / 27 PASS** | Completed in `0.816s`. |

### `tests/test_api.py` Coverage Summary
- `test_health_contract` — Verifies `GET /health` returns HTTP `200` and exact JSON contract.
- `test_ready_endpoint_validates_real_artifacts_without_model_download` — Verifies `GET /ready` checks `artifacts/` (`1,225` videos, `384` dims) without loading/downloading MiniLM.
- `test_ready_endpoint_returns_503_when_artifacts_missing` — Verifies `GET /ready` returns HTTP `503` when artifacts are absent.
- `test_recommend_preserves_json_contract` — Verifies exact keys (`recommendations`, `model_version`, `catalog_version`, `match_basis`), 11-char `video_id`, `title`, float `score`, and rate-limit headers.
- `test_recommend_defaults_top_k_to_5` — Verifies default `top_k=5`.
- `test_input_validation_rejects_bad_payloads` — Verifies HTTP `400` on empty/whitespace/`>2000`-char `text`, non-string `text`, `top_k` out of range/boolean/string, extra fields, non-object JSON, and malformed JSON.
- `test_request_size_limit_content_length_and_streaming` — Verifies HTTP `413` on (1) oversized `Content-Length`, (2) chunked/streamed body with no `Content-Length`, and (3) spoofed small `Content-Length` with oversized actual body.
- `test_rate_limiting_returns_429_and_retry_after` — Verifies HTTP `429`, `Retry-After`, and unthrottled `GET /health`.
- `test_cors_allows_configured_origin_and_blocks_unknown_origin` — Verifies `OPTIONS` preflight allows configured origin and omits `Access-Control-Allow-Origin` for unauthorized origins.
- `test_recommend_returns_503_on_unexpected_engine_failure` — Verifies safe HTTP `503` fallback without leaking internals.

---

## 6. Hosting Options Comparison

**Runtime Resource Requirement:** `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2` + CPU-only PyTorch requires **~1.0–1.5 GB RAM** during model loading and inference (single Uvicorn worker). **512 MB free tiers will OOM.**

| Host | Direct Public `POST` & CORS | Recommended Tier / RAM | Cold Start / Scale-to-Zero | Pros & Cons |
| :--- | :---: | :--- | :--- | :--- |
| **Google Cloud Run** *(Recommended)* | Yes | `2 GiB` RAM, `1–2 vCPU`, `--workers 1` | Scale-to-zero (generous monthly free tier: 2M requests, 360k GiB-sec) | Best fit for intermittent personal/MVP traffic; native HTTPS, Docker support, `/ready` startup probe, zero cost when idle. Cold start ~5–15s unless `min-instances=1` or model is baked into image. |
| **Hugging Face Spaces (Docker SDK)** | Yes | Free CPU Basic (`16 GB` RAM, `2 vCPU`) | Sleeps after 48h inactivity | Easiest zero-cost option with plenty of RAM for PyTorch + MiniLM; supports custom `Dockerfile` exposing port `7860` (`PORT=7860`). |
| **Fly.io** | Yes | `shared-cpu-1x` (`2 GB` RAM) | Auto-stop / auto-start machines | Predictable low-latency Docker hosting, fine-grained proxy/TLS control; paid usage (~$10–12/mo if always-on, less with auto-stop). |
| **Railway** | Yes | Hobby / Usage-based (`2 GB` RAM) | Optional sleep | Very fast GitHub-to-Docker deploys; usage-based billing (no permanent free tier). |
| **Render (Web Service)** | Yes | Standard (`2 GB` RAM, paid) | Free tier is `512 MB` RAM (insufficient for PyTorch + MiniLM) | Simple GitHub Docker deploy, but requires paid Starter/Standard tier for >= 1–2 GB RAM. |
| **Streamlit Community Cloud** | **No** | ~1 GB RAM | Sleeps + auth redirect | **NO-GO** for public REST APIs due to edge auth redirects and non-API proxy semantics. |

---

## 7. Deployment Procedure (API-Compatible Host)

### A. Local Verification of FastAPI Entrypoint
```bash
source .venv/bin/activate
uvicorn api:app --host 127.0.0.1 --port 8000 --workers 1
```
Smoke test in a second terminal:
```bash
curl -s http://127.0.0.1:8000/health
curl -s http://127.0.0.1:8000/ready
curl -s -X POST http://127.0.0.1:8000/recommend \
  -H 'Content-Type: application/json' \
  -d '{"text":"I am discouraged about my future","top_k":3}'
```

### B. Container Build & Local Docker Check
```bash
docker build -t eagles-wing-ml-api .
docker run --rm -p 8000:8000 \
  -e EAGLES_WING_ORIGIN="https://your-eagles-wing-frontend.example.com" \
  -e EAGLES_WING_ALLOW_LOCALHOST="false" \
  -e TRUST_PROXY_HEADERS="true" \
  eagles-wing-ml-api
```

### C. Recommended Cloud Deployment (Google Cloud Run Example)
1. **Commit & push** the new API files to GitHub once authorized.
2. **Deploy from source (`Dockerfile`)** with at least `2 GiB` RAM, single worker, and startup/liveness probes:
   ```bash
   gcloud run deploy eagles-wing-ml-api \
     --source . \
     --region us-central1 \
     --memory 2Gi \
     --cpu 1 \
     --concurrency 10 \
     --timeout 60 \
     --allow-unauthenticated \
     --set-env-vars "EAGLES_WING_ORIGIN=https://<your-frontend-domain>,EAGLES_WING_ALLOW_LOCALHOST=false,TRUST_PROXY_HEADERS=true,RATE_LIMIT_REQUESTS=30,RATE_LIMIT_WINDOW_SECONDS=60,PRELOAD_MODEL=true"
   ```
3. **Configure health checks:**
   - Liveness probe: `GET /health`
   - Readiness/Startup probe: `GET /ready` (or `GET /health` with `PRELOAD_MODEL=true`)
4. **Verify deployed HTTPS URL** (no redirects, valid CORS):
   ```bash
   curl -i https://<service-url>/health
   curl -i https://<service-url>/ready
   curl -i -X OPTIONS https://<service-url>/recommend \
     -H "Origin: https://<your-frontend-domain>" \
     -H "Access-Control-Request-Method: POST" \
     -H "Access-Control-Request-Headers: Content-Type"
   curl -i -X POST https://<service-url>/recommend \
     -H "Origin: https://<your-frontend-domain>" \
     -H "Content-Type: application/json" \
     -d '{"text":"I am discouraged about my future","top_k":3}'
   ```

*(Alternative for **Hugging Face Spaces (Docker)**: set `app_port: 7860` in Space README metadata and pass `PORT=7860` in Space Variables alongside `EAGLES_WING_ORIGIN`, `EAGLES_WING_ALLOW_LOCALHOST=false`, and `TRUST_PROXY_HEADERS=true`.)*

### Environment Variables Reference

| Variable | Default | Production Recommendation |
| :--- | :--- | :--- |
| `EAGLES_WING_ORIGIN` | *(unset)* | Exact HTTPS frontend origin (e.g., `https://eagleswing.example.com`) |
| `EAGLES_WING_ORIGINS` | *(unset)* | Optional comma-separated additional HTTPS origins |
| `EAGLES_WING_ALLOW_LOCALHOST` | `true` | `false` in production |
| `MAX_REQUEST_BYTES` | `8192` | `8192` (8 KiB) |
| `RATE_LIMIT_REQUESTS` | `30` | Tune per expected traffic (e.g., `20–60`) |
| `RATE_LIMIT_WINDOW_SECONDS` | `60` | `60` |
| `TRUST_PROXY_HEADERS` | `false` | `true` when behind Cloud Run / Render / Fly.io / HF Spaces reverse proxy |
| `PRELOAD_MODEL` | `false` | `true` if host startup probe allows ~15–30s warm-up; `false` for fast boot + lazy load |

---

## 8. Files Added / Changed

| File | Action | Purpose |
| :--- | :---: | :--- |
| `api.py` | **Added** | Minimal FastAPI REST adapter preserving `GET /health` and `POST /recommend`, adding `GET /ready`, strict validation, streaming request-size limit, rate limiting, and CORS. |
| `requirements-api.txt` | **Added** | Lean API-only dependency specification (excludes Streamlit UI packages). |
| `Dockerfile` | **Added** | CPU-only PyTorch + FastAPI + Uvicorn container image (`--workers 1`, non-root user). |
| `.dockerignore` | **Added** | Excludes `.venv`, `.git`, tests, CSV, Streamlit files, and exports from Docker build context. |
| `tests/test_api.py` | **Added** | Offline automated `unittest` suite (10 endpoint/security/contract tests, zero model downloads). |
| `EAGLES_WING_ML_PUBLIC_API_READINESS_REPORT.md` | **Added** | This readiness report. |

*Note: `fastapi==0.165.0` (and its dependency `opentelemetry-api`) was installed into the local `.venv` for verification; `requirements.txt` and all existing source/artifact files were left untouched.*

---

## 9. Remaining Deployment Blockers

1. **Authorization to Commit & Push:** New files are currently untracked in the local working tree pending user approval.
2. **Target Host Selection & Provisioning:** User must choose and authorize a target host with `>= 1.5–2 GiB` RAM (recommended: Google Cloud Run or Hugging Face Spaces Docker).
3. **Production Origin Configuration:** Exact production HTTPS URL of the Eagles Wing React frontend must be supplied as `EAGLES_WING_ORIGIN` (with `EAGLES_WING_ALLOW_LOCALHOST=false` and `TRUST_PROXY_HEADERS=true`).
4. **First-Request / Cold-Start Model Download Latency:** On a fresh container, `SentenceTransformer` downloads `paraphrase-multilingual-MiniLM-L12-v2` from Hugging Face Hub (~470 MB). For faster cold starts in production, either set `PRELOAD_MODEL=true` with a generous startup probe or add a `RUN python -c "from sentence_transformers import SentenceTransformer; SentenceTransformer('sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2')"` layer to `Dockerfile` during image build.

---

## 10. Final Verdict

- **Streamlit Community Cloud for External REST API:** **NO-GO** — architectural edge auth redirects and idle wake pages prevent reliable unauthenticated `POST /recommend` and browser CORS access.
- **FastAPI Adapter (`api.py`) for Public API Hosting:** **GO** — codebase, contracts, security controls, Docker packaging, and offline automated tests are complete and verified (`27/27 PASS`). Ready to commit, push, and deploy to an API-compatible host once authorized.
