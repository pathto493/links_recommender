"""Automated tests for Eagles Wing ML UDSE 1.0 engine diagnostics, server routes, and UI components.

Runs completely offline using a deterministic stub encoder while validating
real file-based artifacts, ranking parity, API contracts, and UI helpers.
"""
from __future__ import annotations

import asyncio
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import numpy as np

import engine
import server
from streamlit.testing.v1 import AppTest

from ui_components.cards import _render_card_html
from ui_components.constants import (
    DEFAULT_RESULT_COUNT,
    RESULT_COUNT_PRESETS,
    STANDARD_MODE,
    TECHNICAL_MODE,
    TOPIC_CHIPS,
    apply_topic_to_reflection,
    is_valid_youtube_id,
    youtube_thumbnail_url,
    youtube_watch_url,
)
from ui_components.diagnostics import NOT_RECORDED, _fmt_value
from ui_components.theme import MIDNIGHT_GOLD_TOKENS, UDSE_CSS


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


class _FakeRequest:
    """Minimal ASGI-like request stub for testing server.py handlers directly."""

    def __init__(self, body: dict | list | None = None, headers: dict[str, str] | None = None) -> None:
        self._body = body
        self.headers = headers or {}

    async def json(self):
        return self._body


class TestEngineDiagnosticsAndMetrics(unittest.TestCase):
    def setUp(self) -> None:
        self.manifest = json.loads((engine.ART / "manifest.json").read_text(encoding="utf-8"))
        self.catalog = json.loads((engine.ART / "catalog.json").read_text(encoding="utf-8"))
        self.vectors = np.load(engine.ART / "embeddings.npy", allow_pickle=False)
        self.stub_model = _StubModel(dims=self.vectors.shape[1])

    def test_inspect_artifacts_validates_real_artifacts_without_loading_model(self) -> None:
        engine.resources.cache_clear()
        diag = engine.inspect_artifacts()
        self.assertTrue(diag["artifacts_ready"])
        self.assertFalse(diag["model_loaded"])
        self.assertEqual(diag["model"], self.manifest["model"])
        self.assertEqual(diag["catalog_version"], self.manifest["catalog_sha256"][:16])
        self.assertEqual(diag["video_count"], self.manifest["video_count"])
        self.assertEqual(diag["catalog_entries"], len(self.catalog))
        self.assertEqual(diag["embeddings_rows"], self.vectors.shape[0])
        self.assertEqual(diag["dimensions"], self.manifest["dimensions"])
        self.assertEqual(diag["index_format"], self.manifest["index_format"])
        self.assertEqual(diag["runtime_device"], "cpu")
        self.assertIsNone(diag["error"])
        # Absent manifest fields must remain None (never fabricated)
        self.assertIsNone(diag["build_timestamp"])
        self.assertIsNone(diag["index_generation_device"])
        # Confirm inspection did NOT initialize the model cache
        self.assertFalse(engine.is_model_loaded())

    def test_inspect_artifacts_detects_missing_files(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            diag = engine.inspect_artifacts(Path(tmpdir))
            self.assertFalse(diag["artifacts_ready"])
            self.assertIn("Missing artifact files", diag["error"])

    def test_inspect_artifacts_detects_count_mismatch(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp = Path(tmpdir)
            (tmp / "manifest.json").write_text(
                json.dumps({"model": "m", "catalog_sha256": "abc" * 10, "video_count": 5, "dimensions": 4}),
                encoding="utf-8",
            )
            (tmp / "catalog.json").write_text(
                json.dumps([{"video_id": "aaaaaaaaaaa", "title": "One"}]),
                encoding="utf-8",
            )
            np.save(tmp / "embeddings.npy", np.zeros((1, 4), dtype=np.float32), allow_pickle=False)
            diag = engine.inspect_artifacts(tmp)
            self.assertFalse(diag["artifacts_ready"])
            self.assertIn("inconsistency", diag["error"])

    def test_recommend_with_metrics_preserves_ranking_and_tracks_cold_vs_warm(self) -> None:
        stub_resources = (self.manifest, self.catalog, self.vectors, self.stub_model)
        with patch.object(engine, "resources", return_value=stub_resources):
            with patch.object(engine, "is_model_loaded", side_effect=[False, True]):
                cold_outcome = engine.recommend_with_metrics("Seeking peace and faith", top_k=6)
                warm_outcome = engine.recommend_with_metrics("Seeking peace and faith", top_k=6)
            direct = engine.recommend("Seeking peace and faith", top_k=6)

        self.assertEqual(cold_outcome["response"], direct)
        self.assertEqual(warm_outcome["response"], direct)
        self.assertTrue(cold_outcome["metrics"]["cold_start"])
        self.assertFalse(warm_outcome["metrics"]["cold_start"])
        self.assertEqual(warm_outcome["metrics"]["model_load_ms"], 0.0)
        self.assertGreaterEqual(cold_outcome["metrics"]["total_ms"], 0.0)
        self.assertGreaterEqual(warm_outcome["metrics"]["inference_ms"], 0.0)

    def test_recommend_with_metrics_validates_before_loading_model(self) -> None:
        with patch.object(engine, "resources") as mock_resources:
            with self.assertRaises(ValueError):
                engine.recommend_with_metrics("   ", top_k=3)
            with self.assertRaises(ValueError):
                engine.recommend_with_metrics("x" * 2001, top_k=3)
            with self.assertRaises(ValueError):
                engine.recommend_with_metrics("valid", top_k=11)
            mock_resources.assert_not_called()


class TestServerRouteCompatibility(unittest.TestCase):
    def setUp(self) -> None:
        self.manifest = json.loads((engine.ART / "manifest.json").read_text(encoding="utf-8"))
        self.catalog = json.loads((engine.ART / "catalog.json").read_text(encoding="utf-8"))
        self.vectors = np.load(engine.ART / "embeddings.npy", allow_pickle=False)
        self.stub_model = _StubModel(dims=self.vectors.shape[1])

    def test_health_does_not_initialize_model(self) -> None:
        engine.resources.cache_clear()
        resp = asyncio.run(server.health(_FakeRequest()))
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(
            json.loads(resp.body),
            {"status": "ok", "service": "eagles-wing-recommendations"},
        )
        self.assertFalse(engine.is_model_loaded())

    def test_ready_route_returns_dynamic_metadata_without_loading_model(self) -> None:
        engine.resources.cache_clear()
        resp = asyncio.run(server.ready(_FakeRequest()))
        self.assertEqual(resp.status_code, 200)
        body = json.loads(resp.body)
        self.assertEqual(body["status"], "ready")
        self.assertTrue(body["artifacts_ready"])
        self.assertFalse(body["model_loaded"])
        self.assertEqual(body["video_count"], self.manifest["video_count"])
        self.assertEqual(body["dimensions"], self.manifest["dimensions"])
        self.assertEqual(body["catalog_version"], self.manifest["catalog_sha256"][:16])

    def test_recommend_route_preserves_contract(self) -> None:
        stub_resources = (self.manifest, self.catalog, self.vectors, self.stub_model)
        with patch.object(engine, "resources", return_value=stub_resources):
            resp = asyncio.run(
                server.recommendations(_FakeRequest({"text": "Walking in grace", "top_k": 3}))
            )
        self.assertEqual(resp.status_code, 200)
        body = json.loads(resp.body)
        self.assertEqual(
            set(body.keys()),
            {"recommendations", "model_version", "catalog_version", "match_basis"},
        )
        self.assertEqual(len(body["recommendations"]), 3)


class TestUIComponentsAndGuards(unittest.TestCase):
    def test_presets_and_topics_match_spec(self) -> None:
        self.assertEqual(RESULT_COUNT_PRESETS, (3, 6, 10))
        self.assertIn(DEFAULT_RESULT_COUNT, RESULT_COUNT_PRESETS)
        topic_names = [t[0] for t in TOPIC_CHIPS]
        expected = [
            "Grace",
            "Faith",
            "Healing",
            "Peace",
            "Restoration",
            "God's Love",
            "Forgiveness",
            "Wisdom",
            "Purpose",
            "Spiritual Growth",
        ]
        self.assertEqual(topic_names, expected)

    def test_apply_topic_populates_and_assists_without_overflow(self) -> None:
        # Empty input gets starter phrase
        first = apply_topic_to_reflection("", "Peace", "Seeking peace and calm")
        self.assertEqual(first, "Seeking peace and calm")

        # Existing text appends topic gently
        second = apply_topic_to_reflection("I feel tired today", "Grace")
        self.assertEqual(second, "I feel tired today, grace")

        # Duplicate topic is not appended twice
        dup = apply_topic_to_reflection("I need grace today", "Grace")
        self.assertEqual(dup, "I need grace today")

        # Never exceeds max_length
        long_text = "a" * 1998
        capped = apply_topic_to_reflection(long_text, "Spiritual Growth", max_length=2000)
        self.assertLessEqual(len(capped), 2000)

    def test_youtube_url_and_thumbnail_fallback(self) -> None:
        self.assertTrue(is_valid_youtube_id("dQw4w9WgXcQ"))
        self.assertFalse(is_valid_youtube_id("invalid"))
        self.assertEqual(
            youtube_watch_url("dQw4w9WgXcQ"),
            "https://www.youtube.com/watch?v=dQw4w9WgXcQ",
        )
        self.assertEqual(
            youtube_thumbnail_url("dQw4w9WgXcQ"),
            "https://i.ytimg.com/vi/dQw4w9WgXcQ/hqdefault.jpg",
        )
        self.assertIsNone(youtube_thumbnail_url("bad-id"))

        # Card with invalid ID renders branded fallback without broken img tag
        fallback_html = _render_card_html(
            {"video_id": "bad", "title": "Test <Title>", "score": 0.5123},
            rank=1,
            show_technical=False,
        )
        self.assertIn("Preview unavailable", fallback_html)
        self.assertNotIn("<img ", fallback_html)
        self.assertIn("Test &lt;Title&gt;", fallback_html)

    def test_standard_vs_technical_card_rendering(self) -> None:
        item = {"video_id": "dQw4w9WgXcQ", "title": "Walking in Peace", "score": 0.6789}
        std_html = _render_card_html(item, rank=1, show_technical=False)
        tech_html = _render_card_html(item, rank=1, show_technical=True)

        self.assertIn("https://i.ytimg.com/vi/dQw4w9WgXcQ/hqdefault.jpg", std_html)
        self.assertIn("#1", std_html)
        self.assertNotIn("0.6789", std_html)
        self.assertNotIn("%", std_html)

        self.assertIn("Cosine similarity: 0.6789", tech_html)
        self.assertNotIn("%", tech_html)

    def test_diagnostics_not_recorded_fallback(self) -> None:
        self.assertEqual(_fmt_value(None), NOT_RECORDED)
        self.assertEqual(_fmt_value(""), NOT_RECORDED)
        self.assertEqual(_fmt_value("cpu"), "cpu")

    def test_no_hardcoded_catalog_count_in_ui_sources(self) -> None:
        root = Path(__file__).resolve().parent.parent
        ui_files = [root / "ui.py", *sorted((root / "ui_components").glob("*.py"))]
        for path in ui_files:
            content = path.read_text(encoding="utf-8")
            self.assertNotIn("1422", content, f"Hardcoded count found in {path.name}")
            self.assertNotIn("1,422", content, f"Hardcoded count found in {path.name}")

    def test_midnight_gold_dark_theme_tokens_and_config(self) -> None:
        root = Path(__file__).resolve().parent.parent
        config_text = (root / ".streamlit" / "config.toml").read_text(encoding="utf-8")
        self.assertIn('base = "dark"', config_text)
        self.assertIn('backgroundColor = "#0B111C"', config_text)
        self.assertIn('secondaryBackgroundColor = "#141E2D"', config_text)
        self.assertIn('primaryColor = "#D4B780"', config_text)
        self.assertIn('textColor = "#F3EFE7"', config_text)

        expected_palette = {
            "bg": "#0B111C",
            "hero": "#121E30",
            "surface": "#141E2D",
            "surface_secondary": "#1C293B",
            "border": "#2C394C",
            "accent": "#D4B780",
            "text_primary": "#F3EFE7",
            "text_secondary": "#94A3B8",
            "success": "#60A58A",
            "error": "#E89B9B",
        }
        for key, hex_color in expected_palette.items():
            self.assertEqual(MIDNIGHT_GOLD_TOKENS[key], hex_color)
            self.assertIn(hex_color, UDSE_CSS)

        self.assertNotIn("#F7F5F0", UDSE_CSS)
        self.assertNotIn("#000000", UDSE_CSS)


class TestStreamlitUIAppTest(unittest.TestCase):
    """End-to-end headless Streamlit UI journey using streamlit.testing.v1.AppTest."""

    def setUp(self) -> None:
        self.root = Path(__file__).resolve().parent.parent
        self.manifest = json.loads((engine.ART / "manifest.json").read_text(encoding="utf-8"))
        self.catalog = json.loads((engine.ART / "catalog.json").read_text(encoding="utf-8"))
        self.vectors = np.load(engine.ART / "embeddings.npy", allow_pickle=False)
        self.stub_model = _StubModel(dims=self.vectors.shape[1])

    def _all_markdown(self, at: AppTest) -> str:
        return "\n".join(m.value for m in at.markdown)

    def test_full_discovery_journey_standard_and_technical_modes(self) -> None:
        stub_resources = (self.manifest, self.catalog, self.vectors, self.stub_model)
        with patch.object(engine, "resources", return_value=stub_resources):
            at = AppTest.from_file(str(self.root / "ui.py"), default_timeout=15)
            at.run()
            self.assertFalse(at.exception, f"Initial render raised: {at.exception}")

            # 1. Empty state rendered, submit disabled initially
            md = self._all_markdown(at)
            self.assertIn("Eagles Wing", md)
            self.assertIn("Ready when you are", md)
            self.assertIn("0 / 2,000 characters", md)
            self.assertNotIn("ML Runtime Diagnostics", md)
            self.assertTrue(at.button(key="discover_submit_btn").disabled)

            # 2. Click "Peace" topic chip (index 3) -> populates textarea WITHOUT auto-submitting
            at.button(key="topic_chip_3").click().run()
            self.assertFalse(at.exception)
            draft = at.text_area(key="reflection_input").value
            self.assertIn("peace", draft.lower())
            self.assertTrue(at.button(key="topic_chip_3").label.startswith("✓ "))
            self.assertNotIn("last_result", at.session_state)
            self.assertIn("Ready when you are", self._all_markdown(at))
            self.assertFalse(at.button(key="discover_submit_btn").disabled)

            # 3. Select 3-video preset and submit
            at.session_state["result_count_preset"] = 3
            at.session_state["result_count_control"] = 3
            at.button(key="discover_submit_btn").click().run()
            self.assertFalse(at.exception)

            md_std = self._all_markdown(at)
            self.assertIn("Top 3 recommendations", md_std)
            self.assertIn("#1", md_std)
            self.assertIn("#3", md_std)
            self.assertNotIn("Cosine similarity:", md_std)
            self.assertNotIn("ML Runtime Diagnostics", md_std)

            # 4. Switch to Technical Mode -> raw cosine similarity + diagnostics panel
            at.session_state["view_mode"] = TECHNICAL_MODE
            at.session_state["view_mode_control"] = TECHNICAL_MODE
            at.run()
            self.assertFalse(at.exception)

            md_tech = self._all_markdown(at)
            self.assertIn("Cosine similarity:", md_tech)
            self.assertIn("ML Runtime Diagnostics", md_tech)
            self.assertIn(f"{self.manifest['video_count']:,}", md_tech)
            self.assertIn(f"{self.manifest['dimensions']}d", md_tech)
            self.assertIn(self.manifest["catalog_sha256"][:16], md_tech)
            self.assertIn("Not Recorded", md_tech)

            # 5. Clear button resets reflection and results
            at.button(key="clear_reflection_btn").click().run()
            self.assertFalse(at.exception)
            self.assertEqual(at.text_area(key="reflection_input").value, "")
            self.assertIn("Ready when you are", self._all_markdown(at))

    def test_over_limit_input_shows_warning_and_disables_submit(self) -> None:
        at = AppTest.from_file(str(self.root / "ui.py"), default_timeout=15)
        at.run()
        at.text_area(key="reflection_input").set_value("a" * 2005).run()
        self.assertFalse(at.exception)
        self.assertTrue(at.button(key="discover_submit_btn").disabled)
        self.assertTrue(any("2,000" in w.value for w in at.warning))

    def test_error_state_renders_cleanly_on_engine_failure(self) -> None:
        with patch.object(engine, "recommend_with_metrics", side_effect=OSError("artifacts missing")):
            at = AppTest.from_file(str(self.root / "ui.py"), default_timeout=15)
            at.run()
            at.text_area(key="reflection_input").set_value("Seeking peace").run()
            at.button(key="discover_submit_btn").click().run()
            self.assertFalse(at.exception)
            self.assertTrue(any("Unable to generate recommendations" in e.value for e in at.error))


if __name__ == "__main__":
    unittest.main()
