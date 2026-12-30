"""MVPUIR 1.1.1 regression tests: header HTML, explicit Watch, compact More, and shared modal."""
from __future__ import annotations

from pathlib import Path
import unittest
from unittest.mock import MagicMock, patch

from streamlit.testing.v1 import AppTest

from ui_components.cards import _render_rec_preview_html
from ui_components.constants import STANDARD_MODE, TECHNICAL_MODE
from ui_components.header import build_header_html
from ui_components.player import _build_youtube_player_html
from ui_components.playback_state import (
    EYPI_ACTIVE_INDEX,
    EYPI_ACTIVE_VIDEO,
    EYPI_LAST_BROWSED_INDEX,
    EYPI_LINK_INPUT,
    EYPI_MODAL_VIEW,
    EYPI_SOURCE,
    EYPI_VIEW,
    MODAL_VIEW_PLAYER,
    MODAL_VIEW_QUEUE,
    SOURCE_MANUAL,
    SOURCE_RECOMMENDATION,
    VIEW_DISCOVER,
    VIEW_WATCH_BY_LINK,
    dismiss_video_modal,
    init_playback_state,
    load_manual_url,
    open_modal_queue,
    return_to_modal_player,
    select_recommendation,
)


def _sample_recs(count: int = 6) -> list[dict]:
    ids = [
        "aaa111BBB22",
        "bbb222CCC33",
        "ccc333DDD44",
        "ddd444EEE55",
        "eee555FFF66",
        "fff666GGG77",
        "ggg777HHH88",
        "hhh888III99",
        "iii999JJJ00",
        "jjj000KKK11",
    ]
    return [
        {
            "video_id": ids[i],
            "title": f"Encouraging Message #{i + 1} on Grace",
            "score": round(0.95 - i * 0.03, 4),
            "channel": "Eagles Wing" if i == 1 else "",
        }
        for i in range(count)
    ]


def _mock_outcome(recs: list[dict]) -> dict:
    return {
        "response": {
            "recommendations": recs,
            "model_version": "mock-minilm",
            "catalog_version": "abc123def4567890",
            "match_basis": "video titles only",
        },
        "metrics": {
            "cold_start": False,
            "model_load_ms": 0.0,
            "inference_ms": 5.2,
            "total_ms": 5.2,
            "runtime_device": "cpu",
        },
    }


class TestMVPUIRMarkupAndState(unittest.TestCase):
    """Covers header HTML safety, row preview markup, and modal state transitions."""

    def test_01_02_header_html_has_no_blank_lines_or_indented_code_blocks(self) -> None:
        for is_tech in (False, True):
            markup = build_header_html(is_technical=is_tech)
            self.assertNotIn("\n\n", markup)
            for line in markup.splitlines():
                self.assertFalse(
                    line.startswith("    "),
                    f"Header HTML line has >=4 leading spaces (Markdown code block risk): {line!r}",
                )
            self.assertEqual(markup.count("<div"), markup.count("</div>"))
            self.assertIn("Eagles Wing", markup)
            self.assertNotIn("<pre>", markup)
            self.assertNotIn("<code>", markup)
            if is_tech:
                self.assertIn("Technical", markup)
            else:
                self.assertNotIn("ew-mode-pill", markup)

    def test_rec_preview_html_escapes_title_and_separates_thumb_from_info(self) -> None:
        item = {"video_id": "aaa111BBB22", "title": "Peace <script>alert(1)</script>", "score": 0.88}
        std = _render_rec_preview_html(item, rank=1, show_technical=False)
        self.assertIn("ew-rec-thumb", std)
        self.assertIn("ew-rec-info", std)
        self.assertIn("&lt;script&gt;", std)
        self.assertNotIn("<script>", std)
        self.assertNotIn("Cosine similarity:", std)

        tech = _render_rec_preview_html(item, rank=1, show_technical=True, is_selected=True)
        self.assertIn("Cosine similarity: 0.8800", tech)
        self.assertIn("Selected", tech)

    def test_modal_queue_and_dismissal_pure_state(self) -> None:
        state: dict = {"last_result": {"recommendations": _sample_recs(6)}, "last_metrics": {"inference_ms": 5.2}}
        init_playback_state(state)
        self.assertEqual(state[EYPI_MODAL_VIEW], MODAL_VIEW_PLAYER)

        select_recommendation(state, state["last_result"]["recommendations"], 4)
        self.assertEqual(state[EYPI_ACTIVE_INDEX], 4)
        self.assertEqual(state[EYPI_LAST_BROWSED_INDEX], 4)
        self.assertEqual(state[EYPI_MODAL_VIEW], MODAL_VIEW_PLAYER)

        open_modal_queue(state)
        self.assertEqual(state[EYPI_MODAL_VIEW], MODAL_VIEW_QUEUE)
        # Returning to player preserves active video
        return_to_modal_player(state)
        self.assertEqual(state[EYPI_MODAL_VIEW], MODAL_VIEW_PLAYER)
        self.assertEqual(state[EYPI_ACTIVE_INDEX], 4)

        # Authoritative dismissal clears playback but preserves last_browsed, results, and metrics
        open_modal_queue(state)
        dismiss_video_modal(state)
        self.assertIsNone(state[EYPI_ACTIVE_VIDEO])
        self.assertIsNone(state[EYPI_ACTIVE_INDEX])
        self.assertIsNone(state[EYPI_SOURCE])
        self.assertEqual(state[EYPI_MODAL_VIEW], MODAL_VIEW_PLAYER)
        self.assertEqual(state[EYPI_LAST_BROWSED_INDEX], 4)
        self.assertEqual(len(state["last_result"]["recommendations"]), 6)
        self.assertEqual(state["last_metrics"]["inference_ms"], 5.2)

    def test_youtube_player_html_has_1x_2x_speed_toggle_and_rejects_bad_ids(self) -> None:
        html_doc = _build_youtube_player_html("dQw4w9WgXcQ")
        self.assertIn("dQw4w9WgXcQ", html_doc)
        self.assertIn("setPlaybackRate", html_doc)
        self.assertIn("ew-spd-1", html_doc)
        self.assertIn("ew-spd-2", html_doc)
        with self.assertRaises(ValueError):
            _build_youtube_player_html("bad-id<script>")

    def test_manual_load_resets_modal_view_to_player(self) -> None:
        state: dict = {}
        init_playback_state(state)
        open_modal_queue(state)
        res = load_manual_url(state, "https://youtu.be/zzz999YYY88")
        self.assertTrue(res.ok)
        self.assertEqual(state[EYPI_MODAL_VIEW], MODAL_VIEW_PLAYER)
        self.assertEqual(state[EYPI_SOURCE], SOURCE_MANUAL)


class TestMVPUIRModalAppJourneys(unittest.TestCase):
    """End-to-end AppTest integration tests for MVPUIR 1.1.1 modal playback & UI."""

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

    def test_explicit_watch_cta_modal_navigation_integrated_queue_and_dismissal(self) -> None:
        recs = _sample_recs(10)
        mock_rec = MagicMock(return_value=_mock_outcome(recs))
        with patch("engine.recommend_with_metrics", mock_rec):
            at = AppTest.from_file(self.ui_path, default_timeout=15).run()
            self.assertFalse(at.exception)

            # Header renders cleanly with zero code blocks
            self.assertEqual(len(at.code), 0)
            self.assertEqual(len(self._active_players(at)), 0)

            # Select Grace (index 0) and search 10 messages
            at.button(key="topic_chip_0").click().run()
            at.session_state["result_count_preset"] = 10
            at.session_state["result_count_control"] = 10
            at.button(key="discover_submit_btn").click().run()
            self.assertEqual(mock_rec.call_count, 1)

            # Explicit primary Watch CTA visible on every valid recommendation
            watch_btn_8 = at.button(key="eypi_watch_btn_1_7")
            self.assertEqual(watch_btn_8.label, "▶ Watch")
            self.assertFalse(watch_btn_8.disabled)

            # Concise summary wording ("Matched by video title", not verbose duplicate)
            md_results = self._all_markdown(at)
            self.assertIn("10 messages on Grace", md_results)
            self.assertIn("Matched by video title", md_results)
            self.assertNotIn("Tap a message to watch", md_results)

            # Click Watch on #8 (index 7) -> opens shared modal, 1 embed, list still mounted!
            watch_btn_8.click().run()
            self.assertFalse(at.exception)
            self.assertEqual(mock_rec.call_count, 1)
            self.assertEqual(len(self._active_players(at)), 1)
            self.assertTrue(
                self._player_contains_id(self._active_players(at)[0], "hhh888III99")
            )
            self.assertIn("8 of 10", self._all_markdown(at))
            self.assertIn("eypi_watch_btn_1_0", {b.key for b in at.button})

            # Next -> #9, Previous -> #8 inside same modal, zero extra ML
            at.button(key="eypi_next_btn").click().run()
            self.assertEqual(at.session_state[EYPI_ACTIVE_INDEX], 8)
            self.assertEqual(len(self._active_players(at)), 1)
            at.button(key="eypi_prev_btn").click().run()
            self.assertEqual(at.session_state[EYPI_ACTIVE_INDEX], 7)
            self.assertEqual(mock_rec.call_count, 1)

            # Open integrated queue ("All 10") inside the same modal
            at.button(key="mfvdex_all_messages_btn").click().run()
            self.assertEqual(at.session_state[EYPI_MODAL_VIEW], MODAL_VIEW_QUEUE)
            self.assertIn("mfvdex_modal_back_to_player", {b.key for b in at.button})
            # Dismissing queue ("← Back to video") preserves selection (#8)
            at.button(key="mfvdex_modal_back_to_player").click().run()
            self.assertEqual(at.session_state[EYPI_MODAL_VIEW], MODAL_VIEW_PLAYER)
            self.assertEqual(at.session_state[EYPI_ACTIVE_INDEX], 7)
            self.assertEqual(len(self._active_players(at)), 1)

            # Open queue again and pick #5 (index 4) -> returns to player with #5
            at.button(key="mfvdex_all_messages_btn").click().run()
            at.button(key="mfvdex_queue_btn_1_4").click().run()
            self.assertEqual(at.session_state[EYPI_MODAL_VIEW], MODAL_VIEW_PLAYER)
            self.assertEqual(at.session_state[EYPI_ACTIVE_INDEX], 4)
            self.assertEqual(len(self._active_players(at)), 1)
            self.assertTrue(
                self._player_contains_id(self._active_players(at)[0], "eee555FFF66")
            )

            # Dismiss modal via Close -> 0 embeds, list/reflection/metrics/last_browsed preserved
            at.button(key="eypi_close_player_btn").click().run()
            self.assertFalse(at.exception)
            self.assertEqual(len(self._active_players(at)), 0)
            self.assertIsNone(at.session_state[EYPI_ACTIVE_VIDEO])
            self.assertEqual(at.session_state[EYPI_LAST_BROWSED_INDEX], 4)
            self.assertEqual(at.button(key="mfvdex_resume_last_btn").label, "Resume #5")
            self.assertEqual(mock_rec.call_count, 1)

            # Unrelated rerun must NOT reopen the dismissed modal and stays in Standard mode
            at.run()
            self.assertEqual(at.session_state["view_mode"], STANDARD_MODE)
            self.assertNotIn("view_mode_control", at.session_state)
            self.assertEqual(len(self._active_players(at)), 0)
            self.assertIsNone(at.session_state[EYPI_ACTIVE_VIDEO])
            self.assertEqual(mock_rec.call_count, 1)

    def test_more_watch_here_opens_modal_and_invalid_id_disables_watch(self) -> None:
        recs = [
            {"video_id": "invalid-id", "title": "Corrupted Entry", "score": 0.9},
            {"video_id": "aaa111BBB22", "title": "Valid Entry", "score": 0.8},
        ]
        mock_rec = MagicMock(return_value=_mock_outcome(recs))
        with patch("engine.recommend_with_metrics", mock_rec):
            at = AppTest.from_file(self.ui_path, default_timeout=15).run()
            at.text_area(key="reflection_input").set_value("Grace").run()
            at.button(key="discover_submit_btn").click().run()

            bad_btn = at.button(key="eypi_watch_btn_1_0")
            self.assertTrue(bad_btn.disabled)
            self.assertEqual(bad_btn.label, "Video unavailable")

            # Secondary More -> Watch Here opens the shared modal cleanly
            at.button(key="mfvdex_more_watch_1_1").click().run()
            self.assertFalse(at.exception)
            self.assertEqual(len(self._active_players(at)), 1)
            self.assertEqual(at.session_state[EYPI_ACTIVE_INDEX], 1)
            self.assertEqual(mock_rec.call_count, 1)

    def test_manual_link_modal_hides_queue_and_preserves_input_on_close(self) -> None:
        mock_rec = MagicMock(return_value=_mock_outcome(_sample_recs(3)))
        with patch("engine.recommend_with_metrics", mock_rec):
            at = AppTest.from_file(self.ui_path, default_timeout=15).run()
            at.session_state[EYPI_VIEW] = VIEW_WATCH_BY_LINK
            at.session_state["eypi_view_control"] = VIEW_WATCH_BY_LINK
            at.run()

            at.text_input(key="eypi_link_input_widget").set_value(
                "https://youtu.be/dQw4w9WgXcQ"
            ).run()
            at.button(key="eypi_load_link_btn").click().run()
            self.assertEqual(len(self._active_players(at)), 1)
            self.assertEqual(at.session_state[EYPI_SOURCE], SOURCE_MANUAL)
            btn_keys = {b.key for b in at.button}
            self.assertNotIn("eypi_prev_btn", btn_keys)
            self.assertNotIn("eypi_next_btn", btn_keys)
            self.assertNotIn("mfvdex_all_messages_btn", btn_keys)

            # Close modal -> removes embed, preserves manual link input
            at.button(key="eypi_close_player_btn").click().run()
            self.assertEqual(len(self._active_players(at)), 0)
            self.assertEqual(at.session_state[EYPI_LINK_INPUT], "https://youtu.be/dQw4w9WgXcQ")
            self.assertEqual(mock_rec.call_count, 0)


if __name__ == "__main__":
    unittest.main()
