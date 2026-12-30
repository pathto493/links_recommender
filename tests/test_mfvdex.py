"""Comprehensive pure-state and Streamlit AppTest suite for MFVDEX 1.1."""
from __future__ import annotations

from pathlib import Path
import unittest
from unittest.mock import MagicMock, patch

from streamlit.testing.v1 import AppTest

from ui_components.constants import STANDARD_MODE, TECHNICAL_MODE, TOPIC_CHIPS
from ui_components.playback_state import (
    EYPI_ACTIVE_INDEX,
    EYPI_ACTIVE_VIDEO,
    EYPI_COMPOSER_EXPANDED,
    EYPI_LAST_BROWSED_INDEX,
    EYPI_LINK_INPUT,
    EYPI_REFLECTION_DRAFT,
    EYPI_SOURCE,
    EYPI_SUBMITTED_QUERY,
    EYPI_SUBMITTED_TOPIC,
    EYPI_TOPICS_EXPANDED,
    EYPI_VIEW,
    SOURCE_MANUAL,
    SOURCE_RECOMMENDATION,
    VIEW_DISCOVER,
    VIEW_WATCH_BY_LINK,
    cancel_edit_search,
    close_player,
    detect_submitted_topic,
    get_up_next_indices,
    init_playback_state,
    on_reflection_cleared,
    on_search_succeeded,
    open_edit_search,
    reconcile_active_selection,
    select_recommendation,
    toggle_topics_expanded,
)
from ui_components.states import format_search_summary_heading


def _six_recs() -> list[dict]:
    return [
        {"video_id": "aaa111BBB22", "title": "Faith Over Fear", "score": 0.9412},
        {"video_id": "bbb222CCC33", "title": "Walking by Faith", "score": 0.9105},
        {"video_id": "ccc333DDD44", "title": "Standing on Promises", "score": 0.8840},
        {"video_id": "ddd444EEE55", "title": "Strength in Waiting", "score": 0.8611},
        {"video_id": "eee555FFF66", "title": "Trusting God Today", "score": 0.8390, "channel": "Eagles Wing"},
        {"video_id": "fff666GGG77", "title": "Unshakeable Hope", "score": 0.8120},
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
            "inference_ms": 6.5,
            "total_ms": 6.5,
            "runtime_device": "cpu",
        },
    }


class TestMFVDEXPureState(unittest.TestCase):
    """Pure state tests for MFVDEX 1.1 navigation, summary privacy, and Up Next."""

    def test_detect_submitted_topic_protects_private_free_text(self) -> None:
        self.assertEqual(detect_submitted_topic("Faith", TOPIC_CHIPS), "Faith")
        faith_starter = dict(TOPIC_CHIPS)["Faith"]
        self.assertEqual(detect_submitted_topic(faith_starter, TOPIC_CHIPS), "Faith")
        # Free-text private reflection must return None (never leaked into headings)
        self.assertIsNone(
            detect_submitted_topic("My private family struggle with faith today", TOPIC_CHIPS)
        )
        self.assertEqual(format_search_summary_heading(6, "Faith"), "6 messages on Faith")
        self.assertEqual(format_search_summary_heading(6, None), "6 messages found")
        self.assertEqual(format_search_summary_heading(1, None), "1 message found")

    def test_edit_and_cancel_search_keeps_submitted_metadata_distinct_from_draft(self) -> None:
        state: dict = {}
        init_playback_state(state)
        faith_starter = dict(TOPIC_CHIPS)["Faith"]
        on_search_succeeded(state, faith_starter, TOPIC_CHIPS, has_results=True)
        self.assertFalse(state[EYPI_COMPOSER_EXPANDED])
        self.assertEqual(state[EYPI_SUBMITTED_TOPIC], "Faith")

        open_edit_search(state)
        self.assertTrue(state[EYPI_COMPOSER_EXPANDED])
        # Unsent draft edit must NOT alter submitted query or topic
        state[EYPI_REFLECTION_DRAFT] = "Unsent private draft about work"
        cancel_edit_search(state, has_results=True)
        self.assertFalse(state[EYPI_COMPOSER_EXPANDED])
        self.assertEqual(state[EYPI_SUBMITTED_TOPIC], "Faith")
        self.assertEqual(state[EYPI_SUBMITTED_QUERY], faith_starter)

    def test_last_browsed_index_survives_close_and_resets_on_clear(self) -> None:
        state: dict = {}
        recs = _six_recs()
        select_recommendation(state, recs, 4)
        self.assertEqual(state[EYPI_ACTIVE_INDEX], 4)
        self.assertEqual(state[EYPI_LAST_BROWSED_INDEX], 4)

        close_player(state)
        self.assertIsNone(state[EYPI_ACTIVE_INDEX])
        self.assertEqual(state[EYPI_LAST_BROWSED_INDEX], 4)

        on_reflection_cleared(state)
        self.assertIsNone(state[EYPI_LAST_BROWSED_INDEX])
        self.assertTrue(state[EYPI_COMPOSER_EXPANDED])

    def test_up_next_indices_skip_invalid_and_never_repeat_active(self) -> None:
        recs = [
            {"video_id": "aaa111BBB22", "title": "1"},
            {"video_id": "invalid-id", "title": "bad"},
            {"video_id": "ccc333DDD44", "title": "3"},
            {"video_id": "ddd444EEE55", "title": "4"},
        ]
        self.assertEqual(get_up_next_indices(recs, 0, limit=2), [2, 3])
        self.assertEqual(get_up_next_indices(recs, 3, limit=2), [2, 0])
        self.assertEqual(get_up_next_indices(recs, 2, limit=2), [3, 0])

    def test_toggle_topics_expanded(self) -> None:
        state: dict = {}
        init_playback_state(state)
        self.assertFalse(state[EYPI_TOPICS_EXPANDED])
        self.assertTrue(toggle_topics_expanded(state))
        self.assertFalse(toggle_topics_expanded(state))

    def test_stale_selection_reconciles_cleanly(self) -> None:
        state: dict = {}
        recs = _six_recs()
        select_recommendation(state, recs, 4)
        # Replacing list with different video IDs invalidates active selection
        different = [{"video_id": "zzz999YYY88", "title": "Other"}] * 6
        reconcile_active_selection(state, different)
        self.assertIsNone(state[EYPI_ACTIVE_VIDEO])


class TestMFVDEXAppJourneys(unittest.TestCase):
    """End-to-end headless Streamlit AppTest verification for MFVDEX 1.1."""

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

    def test_initial_topics_collapse_expand_and_keep_selected_hidden_topic(self) -> None:
        at = AppTest.from_file(self.ui_path, default_timeout=15).run()
        self.assertFalse(at.exception)

        # Initially 4 chips (Grace, Faith, Healing, Peace) + "+6 more", default count 6, 0 embeds
        self.assertEqual(len(at.get("video")), 0)
        self.assertEqual(at.session_state["result_count_preset"], 6)
        self.assertEqual(at.button(key="mfvdex_topics_toggle_btn").label, "+6 more")
        button_keys = {b.key for b in at.button}
        for i in range(4):
            self.assertIn(f"topic_chip_{i}", button_keys)
        self.assertNotIn("topic_chip_7", button_keys)

        # Expand all 10 topics inline -> select "Wisdom" (index 7) -> collapse
        at.button(key="mfvdex_topics_toggle_btn").click().run()
        self.assertEqual(at.button(key="mfvdex_topics_toggle_btn").label, "Fewer topics")
        at.button(key="topic_chip_7").click().run()
        self.assertIn("wisdom", at.text_area(key="reflection_input").value.lower())
        self.assertNotIn("last_result", at.session_state)  # Never auto-submits!

        # Collapse topics -> selected hidden topic "Wisdom" remains identifiable!
        at.button(key="mfvdex_topics_toggle_btn").click().run()
        collapsed_keys = {b.key for b in at.button}
        self.assertIn("topic_chip_7", collapsed_keys)
        self.assertTrue(at.button(key="topic_chip_7").label.startswith("✓ "))

    def test_example_prompt_populates_without_auto_submitting(self) -> None:
        mock_rec = MagicMock(return_value=_mock_outcome(_six_recs()))
        with patch("engine.recommend_with_metrics", mock_rec):
            at = AppTest.from_file(self.ui_path, default_timeout=15).run()
            at.button(key="example_prompt_0").click().run()
            self.assertFalse(at.exception)
            self.assertEqual(mock_rec.call_count, 0)
            self.assertTrue(len(at.text_area(key="reflection_input").value) > 10)
            self.assertFalse(at.button(key="discover_submit_btn").disabled)

    def test_main_journey_faith_six_select_5_next_prev_upnext_close_edit_zero_extra_ml(self) -> None:
        """Exercise Faith -> 6 results -> #5 -> Next (#6) -> Prev (#5) -> #2 -> Close -> Edit."""
        mock_rec = MagicMock(return_value=_mock_outcome(_six_recs()))
        with patch("engine.recommend_with_metrics", mock_rec):
            at = AppTest.from_file(self.ui_path, default_timeout=15).run()
            self.assertFalse(at.exception)

            # 1. Choose Faith (index 1), default 6 messages, submit
            at.button(key="topic_chip_1").click().run()
            faith_draft = at.text_area(key="reflection_input").value
            self.assertIn("faith", faith_draft.lower())
            self.assertEqual(mock_rec.call_count, 0)

            at.button(key="discover_submit_btn").click().run()
            self.assertFalse(at.exception)
            self.assertEqual(mock_rec.call_count, 1)
            self.assertEqual(len(at.get("video")), 0)

            # 2. Composer collapsed into concise summary "6 messages on Faith"
            md_results = self._all_markdown(at)
            self.assertIn("6 messages on Faith", md_results)
            self.assertIn("Matched by video title", md_results)
            self.assertEqual(len(at.text_area), 0)

            # 3. Select #5 (index 4) -> opens shared video modal with 1 embed while keeping list mounted
            at.button(key="eypi_watch_btn_1_4").click().run()
            self.assertFalse(at.exception)
            self.assertEqual(mock_rec.call_count, 1)
            self.assertEqual(len(self._active_players(at)), 1)
            self.assertTrue(
                self._player_contains_id(self._active_players(at)[0], "eee555FFF66")
            )
            md_watch = self._all_markdown(at)
            self.assertIn("5 of 6", md_watch)
            self.assertIn("Trusting God Today", md_watch)
            self.assertIn("Eagles Wing", md_watch)
            self.assertEqual(at.button(key="mfvdex_all_messages_btn").label, "All 6")
            # Background recommendation list remains mounted behind modal
            self.assertIn("eypi_watch_btn_1_0", {b.key for b in at.button})

            # 4. Move Next -> #6 (index 5), Next disabled
            at.button(key="eypi_next_btn").click().run()
            self.assertEqual(mock_rec.call_count, 1)
            self.assertEqual(len(self._active_players(at)), 1)
            self.assertEqual(at.session_state[EYPI_ACTIVE_INDEX], 5)
            self.assertTrue(at.button(key="eypi_next_btn").disabled)
            self.assertFalse(at.button(key="eypi_prev_btn").disabled)

            # 5. Move Previous -> back to #5 (index 4)
            at.button(key="eypi_prev_btn").click().run()
            self.assertEqual(mock_rec.call_count, 1)
            self.assertEqual(at.session_state[EYPI_ACTIVE_INDEX], 4)

            # 6. Open "All 6" queue dialog and select #2 (index 1)
            at.button(key="mfvdex_all_messages_btn").click().run()
            self.assertFalse(at.exception)
            self.assertEqual(mock_rec.call_count, 1)
            at.button(key="mfvdex_queue_btn_1_1").click().run()
            self.assertFalse(at.exception)
            self.assertEqual(mock_rec.call_count, 1)
            self.assertEqual(len(self._active_players(at)), 1)
            self.assertEqual(at.session_state[EYPI_ACTIVE_INDEX], 1)
            self.assertTrue(
                self._player_contains_id(self._active_players(at)[0], "bbb222CCC33")
            )

            # 7. Close Watch -> returns to Results, 0 embeds, Resume #2 preserved
            at.button(key="eypi_close_player_btn").click().run()
            self.assertFalse(at.exception)
            self.assertEqual(mock_rec.call_count, 1)
            self.assertEqual(len(self._active_players(at)), 0)
            self.assertEqual(at.session_state[EYPI_LAST_BROWSED_INDEX], 1)
            self.assertEqual(at.button(key="mfvdex_resume_last_btn").label, "Resume #2")

            # 8. Edit search -> original reflection restored; Cancel returns without ML
            at.button(key="mfvdex_edit_search_btn").click().run()
            self.assertEqual(at.text_area(key="reflection_input").value, faith_draft)
            at.text_area(key="reflection_input").set_value("Unsent private note").run()
            at.button(key="mfvdex_cancel_edit_btn").click().run()
            self.assertEqual(mock_rec.call_count, 1)
            # Results summary must NOT be relabelled by unsent draft!
            md_after_cancel = self._all_markdown(at)
            self.assertIn("6 messages on Faith", md_after_cancel)
            self.assertNotIn("Unsent private note", md_after_cancel)

    def test_private_reflection_never_echoed_in_summary_and_empty_results_handled(self) -> None:
        secret_text = "My deeply personal prayer about family finances"
        mock_rec = MagicMock(side_effect=[_mock_outcome(_six_recs()), _mock_outcome([])])
        with patch("engine.recommend_with_metrics", mock_rec):
            at = AppTest.from_file(self.ui_path, default_timeout=15).run()
            at.text_area(key="reflection_input").set_value(secret_text).run()
            at.button(key="discover_submit_btn").click().run()
            md = self._all_markdown(at)
            self.assertIn("6 messages found", md)
            self.assertNotIn(secret_text, md)

            # Empty results show helpful state with composer available
            at.button(key="mfvdex_edit_search_btn").click().run()
            at.button(key="discover_submit_btn").click().run()
            self.assertIn("No matching messages found", self._all_markdown(at))
            self.assertEqual(len(at.get("video")), 0)

    def test_manual_link_has_no_recommendation_controls_and_lost_widget_keys_recover(self) -> None:
        mock_rec = MagicMock(return_value=_mock_outcome(_six_recs()))
        with patch("engine.recommend_with_metrics", mock_rec):
            at = AppTest.from_file(self.ui_path, default_timeout=15).run()
            at.text_area(key="reflection_input").set_value("Peaceful heart").run()
            at.button(key="discover_submit_btn").click().run()
            self.assertEqual(mock_rec.call_count, 1)

            # Switch to Watch by Link and load a manual video
            at.session_state[EYPI_VIEW] = VIEW_WATCH_BY_LINK
            at.session_state["eypi_view_control"] = VIEW_WATCH_BY_LINK
            at.run()
            at.text_input(key="eypi_link_input_widget").set_value(
                "https://youtu.be/zzz999YYY88"
            ).run()
            at.button(key="eypi_load_link_btn").click().run()
            self.assertEqual(mock_rec.call_count, 1)
            self.assertEqual(len(self._active_players(at)), 1)
            self.assertEqual(at.session_state[EYPI_SOURCE], SOURCE_MANUAL)
            btn_keys = {b.key for b in at.button}
            self.assertNotIn("eypi_prev_btn", btn_keys)
            self.assertNotIn("eypi_next_btn", btn_keys)
            self.assertNotIn("mfvdex_all_messages_btn", btn_keys)

            # Switch away to Discover (unmounts link widget) and back -> recovers from durable EYPI_LINK_INPUT
            at.session_state[EYPI_VIEW] = VIEW_DISCOVER
            at.session_state["eypi_view_control"] = VIEW_DISCOVER
            at.run()
            at.session_state[EYPI_VIEW] = VIEW_WATCH_BY_LINK
            at.session_state["eypi_view_control"] = VIEW_WATCH_BY_LINK
            at.run()
            self.assertEqual(
                at.text_input(key="eypi_link_input_widget").value,
                "https://youtu.be/zzz999YYY88",
            )

            # Close manual player -> removes embed cleanly
            at.button(key="eypi_close_player_btn").click().run()
            self.assertEqual(len(self._active_players(at)), 0)

            # Switch back to Discover -> composer was unmounted; Edit search recovers from durable draft
            at.session_state[EYPI_VIEW] = VIEW_DISCOVER
            at.session_state["eypi_view_control"] = VIEW_DISCOVER
            at.run()
            at.button(key="mfvdex_edit_search_btn").click().run()
            self.assertEqual(at.text_area(key="reflection_input").value, "Peaceful heart")
            self.assertEqual(mock_rec.call_count, 1)

    def test_duplicate_ids_preserve_positional_identity_and_mode_switches_zero_ml(self) -> None:
        dup_recs = [
            {"video_id": "aaa111BBB22", "title": "First Copy", "score": 0.9},
            {"video_id": "aaa111BBB22", "title": "Second Copy", "score": 0.85},
            {"video_id": "ccc333DDD44", "title": "Third", "score": 0.8},
        ]
        mock_rec = MagicMock(return_value=_mock_outcome(dup_recs))
        with patch("engine.recommend_with_metrics", mock_rec):
            at = AppTest.from_file(self.ui_path, default_timeout=15).run()
            at.text_area(key="reflection_input").set_value("Testing duplicates").run()
            at.button(key="discover_submit_btn").click().run()
            at.button(key="eypi_watch_btn_1_1").click().run()
            self.assertEqual(at.session_state[EYPI_ACTIVE_INDEX], 1)
            self.assertIn("2 of 3", self._all_markdown(at))

            # Rerunning stays in Standard mode without extra ML calls or Technical clutter
            at.run()
            self.assertEqual(at.session_state["view_mode"], STANDARD_MODE)
            self.assertNotIn("Cosine similarity:", self._all_markdown(at))
            self.assertEqual(len(self._active_players(at)), 1)
            self.assertEqual(mock_rec.call_count, 1)


if __name__ == "__main__":
    unittest.main()
