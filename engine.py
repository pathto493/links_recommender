"""Lazy-loaded model + portable file index. No user input is persisted."""
import json
import time
from functools import lru_cache
from pathlib import Path
from typing import Any

import numpy as np
from sentence_transformers import SentenceTransformer

ROOT = Path(__file__).resolve().parent
ART = ROOT / "artifacts"

MAX_TEXT_LENGTH = 2000
MIN_TOP_K = 1
MAX_TOP_K = 10
RUNTIME_DEVICE = "cpu"
RETRIEVAL_ALGORITHM = "Cosine similarity (normalized float32 dot product)"


def is_model_loaded() -> bool:
    """Return True if the embedding model and index are already cached in memory."""
    cache_info_fn = getattr(resources, "cache_info", None)
    if callable(cache_info_fn):
        info = cache_info_fn()
        currsize = getattr(info, "currsize", None)
        if isinstance(currsize, int):
            return currsize > 0
    return False


def inspect_artifacts(artifacts_dir: Path | None = None) -> dict[str, Any]:
    """Inspect file-based ML artifacts without initializing the embedding model."""
    art_dir = artifacts_dir or ART
    manifest_path = art_dir / "manifest.json"
    catalog_path = art_dir / "catalog.json"
    embeddings_path = art_dir / "embeddings.npy"

    base: dict[str, Any] = {
        "artifacts_ready": False,
        "model_loaded": is_model_loaded(),
        "model": None,
        "catalog_version": None,
        "video_count": None,
        "catalog_entries": None,
        "embeddings_rows": None,
        "dimensions": None,
        "embeddings_dtype": None,
        "index_format": None,
        "retrieval_algorithm": RETRIEVAL_ALGORITHM,
        "runtime_device": RUNTIME_DEVICE,
        "build_timestamp": None,
        "index_generation_device": None,
        "error": None,
    }

    missing = [p.name for p in (manifest_path, catalog_path, embeddings_path) if not p.is_file()]
    if missing:
        base["error"] = f"Missing artifact files: {', '.join(missing)}"
        return base

    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        catalog = json.loads(catalog_path.read_text(encoding="utf-8"))
        vectors = np.load(embeddings_path, mmap_mode="r", allow_pickle=False)
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        base["error"] = f"Failed to read artifacts: {exc}"
        return base

    if not isinstance(manifest, dict) or not isinstance(catalog, list):
        base["error"] = "Invalid manifest or catalog structure"
        return base

    expected_count = manifest.get("video_count")
    expected_dims = manifest.get("dimensions")
    catalog_sha = str(manifest.get("catalog_sha256") or "")

    base.update({
        "model": manifest.get("model"),
        "catalog_version": catalog_sha[:16] if catalog_sha else None,
        "video_count": expected_count,
        "catalog_entries": len(catalog),
        "embeddings_rows": int(vectors.shape[0]) if vectors.ndim >= 1 else None,
        "dimensions": int(vectors.shape[1]) if vectors.ndim == 2 else expected_dims,
        "embeddings_dtype": str(vectors.dtype),
        "index_format": manifest.get("index_format"),
        "build_timestamp": manifest.get("build_timestamp") or manifest.get("built_at"),
        "index_generation_device": manifest.get("index_generation_device") or manifest.get("build_device"),
    })

    if (
        len(catalog) == 0
        or len(catalog) != expected_count
        or vectors.ndim != 2
        or vectors.shape[0] != len(catalog)
        or (expected_dims is not None and vectors.shape[1] != expected_dims)
    ):
        base["error"] = "Index/catalog inconsistency; rebuild artifacts"
        return base

    base["artifacts_ready"] = True
    return base


def _validate_inputs(text: str, top_k: int) -> None:
    if not isinstance(text, str) or not text.strip() or len(text) > MAX_TEXT_LENGTH:
        raise ValueError(f"text must contain 1–{MAX_TEXT_LENGTH} characters")
    if not isinstance(top_k, int) or isinstance(top_k, bool) or not MIN_TOP_K <= top_k <= MAX_TOP_K:
        raise ValueError(f"top_k must be an integer between {MIN_TOP_K} and {MAX_TOP_K}")


@lru_cache(maxsize=1)
def resources():
    manifest = json.loads((ART / "manifest.json").read_text(encoding="utf-8"))
    catalog = json.loads((ART / "catalog.json").read_text(encoding="utf-8"))
    vectors = np.load(ART / "embeddings.npy", allow_pickle=False)
    if len(catalog) != len(vectors) or manifest["video_count"] != len(catalog):
        raise ValueError("Index/catalog inconsistency; rebuild artifacts")
    model = SentenceTransformer(manifest["model"], device=RUNTIME_DEVICE)
    return manifest, catalog, vectors, model


def recommend(text: str, top_k: int = 5):
    _validate_inputs(text, top_k)
    manifest, catalog, vectors, model = resources()
    q = model.encode([text.strip()], normalize_embeddings=True, convert_to_numpy=True)[0]
    scores = vectors @ q
    best = np.argsort(-scores)[:top_k]
    return {
        "recommendations": [
            {"video_id": catalog[int(i)]["video_id"],
             "title": catalog[int(i)]["title"],
             "score": round(float(scores[i]), 4)} for i in best
        ],
        "model_version": manifest["model"],
        "catalog_version": manifest["catalog_sha256"][:16],
        "match_basis": "video titles only"
    }


def recommend_with_metrics(text: str, top_k: int = 5) -> dict[str, Any]:
    """Run recommendation while measuring cold-start load vs warm inference latency."""
    _validate_inputs(text, top_k)
    was_loaded = is_model_loaded()
    t_start = time.perf_counter()
    resources()
    t_ready = time.perf_counter()
    result = recommend(text, top_k)
    t_end = time.perf_counter()

    cold_start = not was_loaded
    model_load_ms = round((t_ready - t_start) * 1000.0, 2) if cold_start else 0.0
    inference_ms = round((t_end - t_ready) * 1000.0, 2)
    total_ms = round((t_end - t_start) * 1000.0, 2)

    return {
        "response": result,
        "metrics": {
            "cold_start": cold_start,
            "model_load_ms": model_load_ms,
            "inference_ms": inference_ms,
            "total_ms": total_ms,
            "runtime_device": RUNTIME_DEVICE,
        },
    }
