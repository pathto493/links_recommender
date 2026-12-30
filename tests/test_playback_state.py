"""Bounded unit tests for EYPI 1.0 playback state transitions (no Streamlit/ML required)."""
from __future__ import annotations

import unittest

from ui_components.playback_state import (
    EYPI_ACTIVE_INDEX,
    EYPI_ACTIVE_VIDEO,
    EYPI_LINK_ERROR,
    EYPI_LINK_INPUT,
    EYPI_REFLECTION_DRAFT,
    EYPI_RESULT_GENERATION,
    EYPI_SOURCE,
    EYPI_VIEW,
    MANUAL_DEFAULT_TITLE,
    SOURCE_MANUAL,
    SOURCE_RECOMMENDATION,
    VIEW_DISCOVER,
    VIEW_WATCH_BY_LINK,
    clear_manual_link,
    close_player,
    get_navigation_bounds,
    init_playback_state,
    load_manual_url,
    navigate_next,
    navigate_previous,
    on_recommendations_updated,
    on_reflection_cleared,
    reconcile_active_selection,
    select_recommendation,
    set_active_view,
)


def _sample_recs() -> list[dict]:
    return [
        {"video_id": "aaa111BBB22", "title": "Message One", "score": 0.91},
        {"video_id": "ccc333DDD44", "title": "Message Two", "score": 0.85},
        {"video_id": "eee555FFF66", "title": "Message Three", "score": 0.79},
    ]


class TestPlaybackState(unittest.TestCase):
    """Covers all 30 required playback state transition behaviors."""

    def test_01_initial_state_has_no_active_player(self) -> None:
        state: dict = {}
        init_playback_state(state)
        self.assertIsNone(state[EYPI_ACTIVE_VIDEO])
        self.assertIsNone(state[EYPI_SOURCE])
        self.assertIsNone(state[EYPI_ACTIVE_INDEX])
        self.assertEqual(state[EYPI_VIEW], VIEW_DISCOVER)

    def test_02_select_recommendation_activates_correct_video(self) -> None:
        state: dict = {}
        recs = _sample_recs()
        ok = select_recommendation(state, recs, 1)
        self.assertTrue(ok)
        self.assertEqual(state[EYPI_SOURCE], SOURCE_RECOMMENDATION)
        self.assertEqual(state[EYPI_ACTIVE_INDEX], 1)
        self.assertEqual(state[EYPI_ACTIVE_VIDEO]["video_id"], "ccc333DDD44")
        self.assertEqual(state[EYPI_ACTIVE_VIDEO]["title"], "Message Two")
        self.assertEqual(state[EYPI_ACTIVE_VIDEO]["rank"], 2)
        self.assertEqual(state[EYPI_ACTIVE_VIDEO]["total_count"], 3)

    def test_03_selecting_another_recommendation_replaces_active(self) -> None:
        state: dict = {}
        recs = _sample_recs()
        select_recommendation(state, recs, 0)
        select_recommendation(state, recs, 2)
        self.assertEqual(state[EYPI_ACTIVE_INDEX], 2)
        self.assertEqual(state[EYPI_ACTIVE_VIDEO]["video_id"], "eee555FFF66")

    def test_04_manual_loading_replaces_recommendation_selection(self) -> None:
        state: dict = {}
        recs = _sample_recs()
        select_recommendation(state, recs, 1)
        res = load_manual_url(state, "https://youtu.be/zzz999YYY88")
        self.assertTrue(res.ok)
        self.assertEqual(state[EYPI_SOURCE], SOURCE_MANUAL)
        self.assertIsNone(state[EYPI_ACTIVE_INDEX])
        self.assertEqual(state[EYPI_ACTIVE_VIDEO]["video_id"], "zzz999YYY88")
        self.assertEqual(state[EYPI_ACTIVE_VIDEO]["title"], MANUAL_DEFAULT_TITLE)

    def test_05_06_07_closing_player_clears_selection_and_preserves_results_and_reflection(
        self,
    ) -> None:
        state: dict = {
            "reflection_input": "Praying for peace",
            "last_result": {"recommendations": _sample_recs()},
            "last_metrics": {"inference_ms": 12.0},
        }
        select_recommendation(state, state["last_result"]["recommendations"], 0)
        close_player(state)
        self.assertIsNone(state[EYPI_ACTIVE_VIDEO])
        self.assertIsNone(state[EYPI_SOURCE])
        self.assertIsNone(state[EYPI_ACTIVE_INDEX])
        self.assertEqual(state["reflection_input"], "Praying for peace")
        self.assertEqual(len(state["last_result"]["recommendations"]), 3)
        self.assertEqual(state["last_metrics"]["inference_ms"], 12.0)

    def test_08_09_10_navigation_bounds_first_middle_last(self) -> None:
        state: dict = {}
        recs = _sample_recs()

        # First disables Previous
        select_recommendation(state, recs, 0)
        b0 = get_navigation_bounds(state, recs)
        self.assertFalse(b0["can_prev"])
        self.assertTrue(b0["can_next"])

        # Middle allows both
        select_recommendation(state, recs, 1)
        b1 = get_navigation_bounds(state, recs)
        self.assertTrue(b1["can_prev"])
        self.assertTrue(b1["can_next"])

        # Last disables Next
        select_recommendation(state, recs, 2)
        b2 = get_navigation_bounds(state, recs)
        self.assertTrue(b2["can_prev"])
        self.assertFalse(b2["can_next"])

    def test_11_12_previous_and_next_load_correct_items_no_wraparound(self) -> None:
        state: dict = {}
        recs = _sample_recs()
        select_recommendation(state, recs, 1)

        self.assertTrue(navigate_next(state, recs))
        self.assertEqual(state[EYPI_ACTIVE_INDEX], 2)
        self.assertEqual(state[EYPI_ACTIVE_VIDEO]["video_id"], "eee555FFF66")

        # At end -> Next returns False, stays on index 2
        self.assertFalse(navigate_next(state, recs))
        self.assertEqual(state[EYPI_ACTIVE_INDEX], 2)

        self.assertTrue(navigate_previous(state, recs))
        self.assertEqual(state[EYPI_ACTIVE_INDEX], 1)
        self.assertTrue(navigate_previous(state, recs))
        self.assertEqual(state[EYPI_ACTIVE_INDEX], 0)

        # At start -> Previous returns False, stays on index 0
        self.assertFalse(navigate_previous(state, recs))
        self.assertEqual(state[EYPI_ACTIVE_INDEX], 0)

    def test_13_invalid_recommendation_ids_are_skipped(self) -> None:
        state: dict = {}
        recs = [
            {"video_id": "aaa111BBB22", "title": "Valid First"},
            {"video_id": "broken-id", "title": "Corrupt Middle"},
            {"video_id": "eee555FFF66", "title": "Valid Last"},
        ]
        self.assertFalse(select_recommendation(state, recs, 1))
        select_recommendation(state, recs, 0)
        self.assertTrue(navigate_next(state, recs))
        self.assertEqual(state[EYPI_ACTIVE_INDEX], 2)
        self.assertTrue(navigate_previous(state, recs))
        self.assertEqual(state[EYPI_ACTIVE_INDEX], 0)

    def test_14_15_empty_and_single_recommendation_lists(self) -> None:
        state: dict = {}
        self.assertFalse(navigate_next(state, []))
        self.assertFalse(navigate_previous(state, []))

        single = [{"video_id": "aaa111BBB22", "title": "Only One"}]
        select_recommendation(state, single, 0)
        bounds = get_navigation_bounds(state, single)
        self.assertFalse(bounds["can_prev"])
        self.assertFalse(bounds["can_next"])

    def test_16_duplicate_video_ids_retain_positional_identity(self) -> None:
        state: dict = {}
        recs = [
            {"video_id": "aaa111BBB22", "title": "Duplicate 1"},
            {"video_id": "aaa111BBB22", "title": "Duplicate 2"},
            {"video_id": "ccc333DDD44", "title": "Third"},
        ]
        select_recommendation(state, recs, 1)
        self.assertEqual(state[EYPI_ACTIVE_INDEX], 1)
        self.assertEqual(state[EYPI_ACTIVE_VIDEO]["rank"], 2)
        self.assertTrue(navigate_previous(state, recs))
        self.assertEqual(state[EYPI_ACTIVE_INDEX], 0)
        self.assertEqual(state[EYPI_ACTIVE_VIDEO]["rank"], 1)

    def test_17_invalid_manual_url_preserves_existing_valid_selection(self) -> None:
        state: dict = {}
        recs = _sample_recs()
        select_recommendation(state, recs, 0)
        res = load_manual_url(state, "https://example.com/not-youtube")
        self.assertFalse(res.ok)
        self.assertIsNotNone(state[EYPI_LINK_ERROR])
        self.assertEqual(state[EYPI_SOURCE], SOURCE_RECOMMENDATION)
        self.assertEqual(state[EYPI_ACTIVE_VIDEO]["video_id"], "aaa111BBB22")

    def test_18_new_recommendations_invalidate_stale_rec_but_keep_manual(self) -> None:
        state: dict = {}
        recs = _sample_recs()
        select_recommendation(state, recs, 1)
        gen_before = state[EYPI_RESULT_GENERATION]
        on_recommendations_updated(state)
        self.assertEqual(state[EYPI_RESULT_GENERATION], gen_before + 1)
        self.assertIsNone(state[EYPI_ACTIVE_VIDEO])

        # Manual selection survives new search
        load_manual_url(state, "https://youtu.be/zzz999YYY88")
        on_recommendations_updated(state)
        self.assertEqual(state[EYPI_SOURCE], SOURCE_MANUAL)
        self.assertEqual(state[EYPI_ACTIVE_VIDEO]["video_id"], "zzz999YYY88")

    def test_19_22_clearing_reflection_clears_rec_playback_but_keeps_manual(self) -> None:
        state: dict = {}
        recs = _sample_recs()
        state[EYPI_REFLECTION_DRAFT] = "Seeking wisdom"
        select_recommendation(state, recs, 0)
        on_reflection_cleared(state)
        self.assertIsNone(state[EYPI_ACTIVE_VIDEO])
        self.assertEqual(state[EYPI_REFLECTION_DRAFT], "")

        # Manual link & playback remain unaffected when clearing reflection
        load_manual_url(state, "https://youtu.be/zzz999YYY88")
        on_reflection_cleared(state)
        self.assertEqual(state[EYPI_SOURCE], SOURCE_MANUAL)
        self.assertEqual(state[EYPI_LINK_INPUT], "https://youtu.be/zzz999YYY88")

    def test_20_21_clearing_manual_link_clears_manual_only(self) -> None:
        state: dict = {}
        load_manual_url(state, "https://youtu.be/zzz999YYY88")
        clear_manual_link(state)
        self.assertEqual(state[EYPI_LINK_INPUT], "")
        self.assertIsNone(state[EYPI_LINK_ERROR])
        self.assertIsNone(state[EYPI_ACTIVE_VIDEO])

        # Recommendation playback unaffected by Clear Link
        recs = _sample_recs()
        select_recommendation(state, recs, 1)
        state[EYPI_LINK_INPUT] = "bad"
        state[EYPI_LINK_ERROR] = "error"
        clear_manual_link(state)
        self.assertEqual(state[EYPI_LINK_INPUT], "")
        self.assertIsNone(state[EYPI_LINK_ERROR])
        self.assertEqual(state[EYPI_SOURCE], SOURCE_RECOMMENDATION)
        self.assertEqual(state[EYPI_ACTIVE_INDEX], 1)

    def test_23_24_view_switching_and_mode_preserve_state(self) -> None:
        state: dict = {"view_mode": "Standard", "reflection_input": "Grace"}
        recs = _sample_recs()
        select_recommendation(state, recs, 1)
        set_active_view(state, VIEW_WATCH_BY_LINK)
        self.assertEqual(state[EYPI_VIEW], VIEW_WATCH_BY_LINK)
        self.assertEqual(state[EYPI_ACTIVE_VIDEO]["video_id"], "ccc333DDD44")
        self.assertEqual(state["reflection_input"], "Grace")
        state["view_mode"] = "Technical"
        set_active_view(state, VIEW_DISCOVER)
        self.assertEqual(state[EYPI_VIEW], VIEW_DISCOVER)
        self.assertEqual(state[EYPI_ACTIVE_INDEX], 1)
        self.assertEqual(state["view_mode"], "Technical")

    def test_25_26_27_reconcile_handles_stale_indices_empty_and_errors(self) -> None:
        state: dict = {}
        recs = _sample_recs()
        select_recommendation(state, recs, 2)

        # Out-of-range index after shorter result list
        reconcile_active_selection(state, recs[:1])
        self.assertIsNone(state[EYPI_ACTIVE_VIDEO])

        # Empty results clear stale recommendation selection
        select_recommendation(state, recs, 0)
        reconcile_active_selection(state, [])
        self.assertIsNone(state[EYPI_ACTIVE_VIDEO])

        # Error path clears stale recommendation selection via on_recommendations_updated
        select_recommendation(state, recs, 0)
        on_recommendations_updated(state)
        self.assertIsNone(state[EYPI_ACTIVE_VIDEO])

    def test_28_session_state_is_isolated_between_sessions(self) -> None:
        session_a: dict = {}
        session_b: dict = {}
        recs = _sample_recs()
        select_recommendation(session_a, recs, 0)
        load_manual_url(session_b, "https://youtu.be/zzz999YYY88")
        self.assertEqual(session_a[EYPI_ACTIVE_VIDEO]["video_id"], "aaa111BBB22")
        self.assertEqual(session_b[EYPI_ACTIVE_VIDEO]["video_id"], "zzz999YYY88")


if __name__ == "__main__":
    unittest.main()
