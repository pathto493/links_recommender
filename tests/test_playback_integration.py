"""Headless Streamlit AppTest integration tests for EYPI 1.0 workflows.

Uses mocked recommendation execution so no ML model download or index rebuild occurs.
Verifies zero ML calls during playback, navigation, closing, and manual URL loading.
"""
from __future__ import annotations

from pathlib import Path
import unittest
from unittest.mock import MagicMock, patch

from streamlit.testing.v1 import AppTest

from ui_components.constants import TECHNICAL_MODE
from ui_components.playback_state import (
    EYPI_ACTIVE_INDEX,
    EYPI_ACTIVE_VIDEO,
    EYPI_LINK_ERROR,
    EYPI_SOURCE,
    EYPI_VIEW,
    SOURCE_MANUAL,
    SOURCE_RECOMMENDATION,
    VIEW_DISCOVER,
    VIEW_WATCH_BY_LINK,
)


def _mock_outcome(recs: list[dict] | None = None) -> dict:
    items = recs if recs is not None else [
        {"video_id": "aaa111BBB22", "title": "Walking in Peace", "score": 0.9123},
        {"video_id": "ccc333DDD44", "title": "Trusting God in Uncertainty", "score": 0.8456},
        {"video_id": "eee555FFF66", "title": "Resting in Grace", "score": 0.7891},
    ]
    return {
        "response": {
            "recommendations": items,
            "model_version": "mock-minilm",
            "catalog_version": "abc123def4567890",
            "match_basis": "video titles only",
        },
        "metrics": {
            "cold_start": False,
            "model_load_ms": 0.0,
            "inference_ms": 8.4,
            "total_ms": 8.4,
            "runtime_device": "cpu",
        },
    }


class TestPlaybackIntegration(unittest.TestCase):
    def setUp(self) -> None:
        self.ui_path = str(Path(__file__).resolve().parent.parent / "ui.py")

    def _all_markdown(self, at: AppTest) -> str:
        return "\n".join(m.value for m in at.markdown)

    def _active_players(self, at: AppTest) -> list:
        return list(at.get("iframe")) + list(at.get("video"))

    def _player_contains_id(self, player_el, video_id: str) -> bool:
        if hasattr(player_el, "url") and video_id in str(player_el.url):
            return True
        if hasattr(player_el, "proto") and hasattr(player_el.proto, "srcdoc"):
            return video_id in str(player_el.proto.srcdoc)
        return False

    def test_discover_watch_here_navigate_close_and_zero_extra_ml_calls(self) -> None:
        mock_rec = MagicMock(return_value=_mock_outcome())
        with patch("engine.recommend_with_metrics", mock_rec):
            at = AppTest.from_file(self.ui_path, default_timeout=15).run()
            self.assertFalse(at.exception, f"Initial render failed: {at.exception}")

            # Initial state: Discover is default, zero embedded players
            self.assertEqual(at.session_state[EYPI_VIEW], VIEW_DISCOVER)
            self.assertEqual(len(self._active_players(at)), 0)

            # Enter reflection and submit
            at.text_area(key="reflection_input").set_value("Seeking peace and wisdom").run()
            at.button(key="discover_submit_btn").click().run()
            self.assertFalse(at.exception)
            self.assertEqual(mock_rec.call_count, 1)
            self.assertEqual(len(self._active_players(at)), 0)

            # Click Watch Here on recommendation #2 (index 1)
            at.button(key="eypi_watch_btn_1_1").click().run()
            self.assertFalse(at.exception)
            self.assertEqual(mock_rec.call_count, 1)  # No ML rerun!

            videos = self._active_players(at)
            self.assertEqual(len(videos), 1)
            self.assertTrue(self._player_contains_id(videos[0], "ccc333DDD44"))
            self.assertEqual(at.session_state[EYPI_ACTIVE_INDEX], 1)
            self.assertEqual(at.session_state[EYPI_SOURCE], SOURCE_RECOMMENDATION)
            self.assertIn("Selected in player", self._all_markdown(at))
            self.assertIn("Recommendation 2 of 3", self._all_markdown(at))
            self.assertFalse(at.button(key="eypi_prev_btn").disabled)
            self.assertFalse(at.button(key="eypi_next_btn").disabled)

            # Click Next -> recommendation #3 (index 2), Next becomes disabled
            at.button(key="eypi_next_btn").click().run()
            self.assertFalse(at.exception)
            self.assertEqual(mock_rec.call_count, 1)
            self.assertEqual(len(self._active_players(at)), 1)
            self.assertTrue(
                self._player_contains_id(self._active_players(at)[0], "eee555FFF66")
            )
            self.assertTrue(at.button(key="eypi_next_btn").disabled)
            self.assertFalse(at.button(key="eypi_prev_btn").disabled)

            # Click Previous -> back to recommendation #2 (index 1)
            at.button(key="eypi_prev_btn").click().run()
            self.assertFalse(at.exception)
            self.assertEqual(mock_rec.call_count, 1)
            self.assertEqual(at.session_state[EYPI_ACTIVE_INDEX], 1)

            # Standard mode stays active without Technical toggle; active video preserved
            at.run()
            self.assertFalse(at.exception)
            self.assertEqual(len(self._active_players(at)), 1)
            self.assertNotIn("Cosine similarity:", self._all_markdown(at))

            # Close player -> player removed, results & reflection preserved, no ML rerun
            at.button(key="eypi_close_player_btn").click().run()
            self.assertFalse(at.exception)
            self.assertEqual(mock_rec.call_count, 1)
            self.assertEqual(len(self._active_players(at)), 0)
            self.assertIsNone(at.session_state[EYPI_ACTIVE_VIDEO])
            self.assertIn("3 messages found", self._all_markdown(at))

            # Edit search restores preserved reflection without extra ML calls
            at.button(key="mfvdex_edit_search_btn").click().run()
            self.assertFalse(at.exception)
            self.assertEqual(mock_rec.call_count, 1)
            self.assertEqual(
                at.text_area(key="reflection_input").value,
                "Seeking peace and wisdom",
            )

    def test_watch_by_link_valid_invalid_clear_and_view_switching(self) -> None:
        mock_rec = MagicMock(return_value=_mock_outcome())
        with patch("engine.recommend_with_metrics", mock_rec):
            at = AppTest.from_file(self.ui_path, default_timeout=15).run()

            # Generate Discover results first
            at.text_area(key="reflection_input").set_value("Trusting in grace").run()
            at.button(key="discover_submit_btn").click().run()
            self.assertEqual(mock_rec.call_count, 1)

            # Switch to Watch by Link
            at.session_state[EYPI_VIEW] = VIEW_WATCH_BY_LINK
            at.session_state["eypi_view_control"] = VIEW_WATCH_BY_LINK
            at.run()
            self.assertFalse(at.exception)
            self.assertIn("Watch a YouTube Video", self._all_markdown(at))

            # Load valid Shorts URL -> normalizes to canonical watch URL, no ML call
            at.text_input(key="eypi_link_input_widget").set_value(
                "https://www.youtube.com/shorts/zzz999YYY88?si=share123"
            ).run()
            at.button(key="eypi_load_link_btn").click().run()
            self.assertFalse(at.exception)
            self.assertEqual(mock_rec.call_count, 1)
            self.assertEqual(at.session_state[EYPI_SOURCE], SOURCE_MANUAL)
            self.assertEqual(len(self._active_players(at)), 1)
            self.assertTrue(
                self._player_contains_id(self._active_players(at)[0], "zzz999YYY88")
            )
            self.assertIsNone(at.session_state[EYPI_LINK_ERROR])

            # Enter invalid URL -> inline error shown, existing valid video preserved
            at.text_input(key="eypi_link_input_widget").set_value(
                "https://example.com/not-a-video"
            ).run()
            at.button(key="eypi_load_link_btn").click().run()
            self.assertFalse(at.exception)
            self.assertTrue(len(at.error) >= 1)
            self.assertEqual(len(self._active_players(at)), 1)
            self.assertTrue(
                self._player_contains_id(self._active_players(at)[0], "zzz999YYY88")
            )

            # Switch back to Discover -> reflection & recommendations preserved
            at.session_state[EYPI_VIEW] = VIEW_DISCOVER
            at.session_state["eypi_view_control"] = VIEW_DISCOVER
            at.run()
            self.assertFalse(at.exception)
            self.assertIn("3 messages found", self._all_markdown(at))
            self.assertEqual(len(self._active_players(at)), 1)
            at.button(key="mfvdex_edit_search_btn").click().run()
            self.assertEqual(
                at.text_area(key="reflection_input").value,
                "Trusting in grace",
            )

            # Switch back to Watch by Link and Clear Link -> clears input, error, manual player
            at.session_state[EYPI_VIEW] = VIEW_WATCH_BY_LINK
            at.session_state["eypi_view_control"] = VIEW_WATCH_BY_LINK
            at.run()
            at.button(key="eypi_clear_link_btn").click().run()
            self.assertFalse(at.exception)
            self.assertEqual(at.text_input(key="eypi_link_input_widget").value, "")
            self.assertEqual(len(self._active_players(at)), 0)
            self.assertEqual(mock_rec.call_count, 1)

    def test_new_search_invalidates_stale_recommendation_selection(self) -> None:
        first = _mock_outcome()
        second = _mock_outcome(
            [
                {"video_id": "mmm111NNN22", "title": "New Message 1", "score": 0.92},
                {"video_id": "ooo333PPP44", "title": "New Message 2", "score": 0.88},
            ]
        )
        mock_rec = MagicMock(side_effect=[first, second])
        with patch("engine.recommend_with_metrics", mock_rec):
            at = AppTest.from_file(self.ui_path, default_timeout=15).run()
            at.text_area(key="reflection_input").set_value("First reflection").run()
            at.button(key="discover_submit_btn").click().run()
            at.button(key="eypi_watch_btn_1_0").click().run()
            self.assertEqual(len(self._active_players(at)), 1)

            # Close Watch, reopen composer, and run a new search -> clears stale selection
            at.button(key="eypi_close_player_btn").click().run()
            at.button(key="mfvdex_edit_search_btn").click().run()
            at.text_area(key="reflection_input").set_value("Second reflection").run()
            at.button(key="discover_submit_btn").click().run()
            self.assertFalse(at.exception)
            self.assertEqual(len(self._active_players(at)), 0)
            self.assertIsNone(at.session_state[EYPI_ACTIVE_VIDEO])

    def test_invalid_recommendation_id_disables_watch_here_safely(self) -> None:
        bad_outcome = _mock_outcome(
            [
                {"video_id": "invalid-id", "title": "Broken Item", "score": 0.8},
                {"video_id": "aaa111BBB22", "title": "Valid Item", "score": 0.7},
            ]
        )
        with patch("engine.recommend_with_metrics", return_value=bad_outcome):
            at = AppTest.from_file(self.ui_path, default_timeout=15).run()
            at.text_area(key="reflection_input").set_value("Testing invalid ID").run()
            at.button(key="discover_submit_btn").click().run()
            self.assertFalse(at.exception)
            self.assertTrue(at.button(key="eypi_watch_btn_1_0").disabled)
            self.assertFalse(at.button(key="eypi_watch_btn_1_1").disabled)


if __name__ == "__main__":
    unittest.main()
