"""Automated endpoint tests for the FastAPI adapter (api.py).

Runs completely offline without downloading Hugging Face model weights by
injecting a deterministic stub encoder into engine.resources while keeping
real artifact validation and cosine-ranking logic intact.
"""
from __future__ import annotations

import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient
import numpy as np

import api
import engine


class _StubModel:
    """Deterministic unit-norm encoder matching the 384-dim MiniLM vector shape."""

    def __init__(self, dims: int = 384) -> None:
        self.dims = dims

    def encode(self, sentences, normalize_embeddings=True, convert_to_numpy=True):
        out = np.zeros((len(sentences), self.dims), dtype=np.float32)
        for idx, text in enumerate(sentences):
            seed = sum(ord(ch) for ch in text) % self.dims
            out[idx, seed] = 1.0
        return out


class TestFastApiAdapter(unittest.TestCase):
    def setUp(self) -> None:
        self.manifest = json.loads((engine.ART / "manifest.json").read_text(encoding="utf-8"))
        self.catalog = json.loads((engine.ART / "catalog.json").read_text(encoding="utf-8"))
        self.vectors = np.load(engine.ART / "embeddings.npy", allow_pickle=False)
        self.stub_model = _StubModel(dims=self.vectors.shape[1])

    def _client(self, **kwargs) -> TestClient:
        return TestClient(api.create_app(**kwargs))

    def test_health_contract(self) -> None:
        client = self._client()
        resp = client.get("/health")
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(
            resp.json(),
            {"status": "ok", "service": "eagles-wing-recommendations"},
        )

    def test_ready_endpoint_validates_real_artifacts_without_model_download(self) -> None:
        client = self._client()
        resp = client.get("/ready")
        self.assertEqual(resp.status_code, 200)
        body = resp.json()
        self.assertEqual(body["status"], "ready")
        self.assertEqual(body["service"], "eagles-wing-recommendations")
        self.assertTrue(body["artifacts_valid"])
        self.assertEqual(body["video_count"], self.manifest["video_count"])
        self.assertEqual(body["dimensions"], self.manifest["dimensions"])
        self.assertEqual(body["model"], self.manifest["model"])
        self.assertEqual(body["catalog_version"], self.manifest["catalog_sha256"][:16])

    def test_ready_endpoint_returns_503_when_artifacts_missing(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            with patch.object(engine, "ART", Path(tmpdir)):
                client = self._client()
                resp = client.get("/ready")
                self.assertEqual(resp.status_code, 503)
                body = resp.json()
                self.assertEqual(body["status"], "not_ready")
                self.assertIn("Missing artifact files", body["error"])

    def test_recommend_preserves_json_contract(self) -> None:
        stub_resources = (self.manifest, self.catalog, self.vectors, self.stub_model)
        with patch.object(engine, "resources", return_value=stub_resources):
            client = self._client()
            resp = client.post(
                "/recommend",
                json={"text": "I feel discouraged about my future", "top_k": 3},
            )
        self.assertEqual(resp.status_code, 200)
        body = resp.json()
        self.assertEqual(
            set(body.keys()),
            {"recommendations", "model_version", "catalog_version", "match_basis"},
        )
        self.assertEqual(body["model_version"], self.manifest["model"])
        self.assertEqual(body["catalog_version"], self.manifest["catalog_sha256"][:16])
        self.assertEqual(body["match_basis"], "video titles only")
        self.assertEqual(len(body["recommendations"]), 3)
        for item in body["recommendations"]:
            self.assertEqual(set(item.keys()), {"video_id", "title", "score"})
            self.assertEqual(len(item["video_id"]), 11)
            self.assertIsInstance(item["title"], str)
            self.assertIsInstance(item["score"], float)
        self.assertIn("x-ratelimit-limit", resp.headers)
        self.assertIn("x-ratelimit-remaining", resp.headers)

    def test_recommend_defaults_top_k_to_5(self) -> None:
        stub_resources = (self.manifest, self.catalog, self.vectors, self.stub_model)
        with patch.object(engine, "resources", return_value=stub_resources):
            client = self._client()
            resp = client.post("/recommend", json={"text": "Finding hope in hard times"})
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(len(resp.json()["recommendations"]), 5)

    def test_input_validation_rejects_bad_payloads(self) -> None:
        client = self._client()
        bad_payloads = [
            {},
            {"text": ""},
            {"text": "   "},
            {"text": "a" * 2001},
            {"text": 12345},
            {"text": "valid", "top_k": 0},
            {"text": "valid", "top_k": 11},
            {"text": "valid", "top_k": True},
            {"text": "valid", "top_k": "3"},
            {"text": "valid", "top_k": 3, "unexpected": "field"},
        ]
        for payload in bad_payloads:
            with self.subTest(payload=payload):
                resp = client.post("/recommend", json=payload)
                self.assertEqual(resp.status_code, 400)
                self.assertIn("error", resp.json())

        # Non-object JSON and malformed JSON
        resp_list = client.post("/recommend", json=["not", "an", "object"])
        self.assertEqual(resp_list.status_code, 400)
        self.assertIn("error", resp_list.json())

        resp_invalid = client.post(
            "/recommend",
            content=b"{not valid json",
            headers={"Content-Type": "application/json"},
        )
        self.assertEqual(resp_invalid.status_code, 400)
        self.assertIn("error", resp_invalid.json())

    def test_request_size_limit_content_length_and_streaming(self) -> None:
        client = self._client(max_request_bytes=256)

        # 1. Standard request exceeding limit (with Content-Length)
        oversized = json.dumps({"text": "x" * 300}).encode("utf-8")
        resp = client.post(
            "/recommend",
            content=oversized,
            headers={"Content-Type": "application/json"},
        )
        self.assertEqual(resp.status_code, 413)
        self.assertEqual(resp.json(), {"error": "request too large"})

        # 2. Chunked/streamed request with NO Content-Length header
        def chunk_generator():
            yield b'{"text": "'
            yield b"y" * 200
            yield b"z" * 200
            yield b'"}'

        resp_stream = client.post(
            "/recommend",
            content=chunk_generator(),
            headers={"Content-Type": "application/json"},
        )
        self.assertEqual(resp_stream.status_code, 413)
        self.assertEqual(resp_stream.json(), {"error": "request too large"})

        # 3. Spoofed small Content-Length with larger actual body
        resp_spoofed = client.post(
            "/recommend",
            content=oversized,
            headers={"Content-Type": "application/json", "Content-Length": "10"},
        )
        self.assertEqual(resp_spoofed.status_code, 413)
        self.assertEqual(resp_spoofed.json(), {"error": "request too large"})

    def test_rate_limiting_returns_429_and_retry_after(self) -> None:
        stub_resources = (self.manifest, self.catalog, self.vectors, self.stub_model)
        with patch.object(engine, "resources", return_value=stub_resources):
            client = self._client(rate_limit_requests=2, rate_limit_window_seconds=60)
            r1 = client.post("/recommend", json={"text": "first", "top_k": 1})
            r2 = client.post("/recommend", json={"text": "second", "top_k": 1})
            r3 = client.post("/recommend", json={"text": "third", "top_k": 1})
            # Health probe remains unaffected by /recommend rate limit
            r_health = client.get("/health")

        self.assertEqual(r1.status_code, 200)
        self.assertEqual(r1.headers["x-ratelimit-remaining"], "1")
        self.assertEqual(r2.status_code, 200)
        self.assertEqual(r2.headers["x-ratelimit-remaining"], "0")
        self.assertEqual(r3.status_code, 429)
        self.assertEqual(r3.json(), {"error": "rate limit exceeded"})
        self.assertGreaterEqual(int(r3.headers["retry-after"]), 1)
        self.assertEqual(r_health.status_code, 200)

    def test_cors_allows_configured_origin_and_blocks_unknown_origin(self) -> None:
        allowed_origin = "https://eagleswing.example.com"
        client = self._client(
            allowed_origins=api.parse_allowed_origins(
                single_origin=allowed_origin + "/",
                allow_localhost=False,
            )
        )

        # Allowed preflight
        pre_ok = client.options(
            "/recommend",
            headers={
                "Origin": allowed_origin,
                "Access-Control-Request-Method": "POST",
                "Access-Control-Request-Headers": "Content-Type",
            },
        )
        self.assertEqual(pre_ok.status_code, 200)
        self.assertEqual(pre_ok.headers.get("access-control-allow-origin"), allowed_origin)

        # Disallowed origin does not receive ACAO header
        pre_bad = client.options(
            "/recommend",
            headers={
                "Origin": "https://evil.example.net",
                "Access-Control-Request-Method": "POST",
                "Access-Control-Request-Headers": "Content-Type",
            },
        )
        self.assertNotIn("access-control-allow-origin", pre_bad.headers)

    def test_recommend_returns_503_on_unexpected_engine_failure(self) -> None:
        with patch.object(engine, "recommend", side_effect=RuntimeError("model load failed")):
            client = self._client()
            resp = client.post("/recommend", json={"text": "help", "top_k": 2})
        self.assertEqual(resp.status_code, 503)
        self.assertEqual(resp.json(), {"error": "recommendation service unavailable"})


if __name__ == "__main__":
    unittest.main()
