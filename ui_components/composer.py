"""Compact reflection composer, wrapping spiritual topic chips, examples, and count presets."""
from __future__ import annotations

from collections.abc import Callable
import streamlit as st

from engine import MAX_TEXT_LENGTH
from ui_components.constants import (
    DEFAULT_RESULT_COUNT,
    EXAMPLE_PROMPTS,
    RESULT_COUNT_PRESETS,
    TOPIC_CHIPS,
    apply_topic_to_reflection,
)
from ui_components.playback_state import (
    EYPI_REFLECTION_DRAFT,
    EYPI_TOPICS_EXPANDED,
    cancel_edit_search,
    on_reflection_cleared,
    toggle_topics_expanded,
)

REFLECTION_KEY = "reflection_input"
COUNT_KEY = "result_count_preset"
INITIAL_TOPIC_COUNT = 4


def _on_select_topic(topic: str, starter_phrase: str) -> None:
    current = st.session_state.get(REFLECTION_KEY, "")
    updated = apply_topic_to_reflection(
        current_text=current,
        topic=topic,
        starter_phrase=starter_phrase,
        max_length=MAX_TEXT_LENGTH,
    )
    st.session_state[REFLECTION_KEY] = updated
    st.session_state[EYPI_REFLECTION_DRAFT] = updated


def _on_select_example(prompt_text: str) -> None:
    updated = prompt_text[:MAX_TEXT_LENGTH]
    st.session_state[REFLECTION_KEY] = updated
    st.session_state[EYPI_REFLECTION_DRAFT] = updated


def _on_toggle_topics() -> None:
    toggle_topics_expanded(st.session_state)


def _on_cancel_edit() -> None:
    last_result = st.session_state.get("last_result")
    has_results = bool(
        isinstance(last_result, dict) and last_result.get("recommendations")
    )
    cancel_edit_search(st.session_state, has_results=has_results)


def _on_clear_reflection() -> None:
    st.session_state[REFLECTION_KEY] = ""
    st.session_state.pop("last_result", None)
    st.session_state.pop("last_metrics", None)
    st.session_state.pop("last_error", None)
    on_reflection_cleared(st.session_state)


def render_composer(
    has_existing_results: bool = False,
    on_submit: Callable[[], None] | None = None,
) -> tuple[str, int, bool]:
    """Render the compact reflection composer and return (text, top_k, submitted)."""
    if REFLECTION_KEY not in st.session_state:
        st.session_state[REFLECTION_KEY] = str(
            st.session_state.get(EYPI_REFLECTION_DRAFT, "")
        )
    if COUNT_KEY not in st.session_state:
        st.session_state[COUNT_KEY] = DEFAULT_RESULT_COUNT

    with st.container(border=True, key="mfvdex_composer_card"):
        text = st.text_area(
            "What's on your heart?",
            key=REFLECTION_KEY,
            height=96,
            placeholder=(
                "Write a few words about what you are walking through, praying for, "
                "or hoping to understand today..."
            ),
        )
        st.session_state[EYPI_REFLECTION_DRAFT] = text

        char_count = len(text)
        counter_cls = "ew-char-counter"
        if char_count > MAX_TEXT_LENGTH:
            counter_cls += " ew-char-counter--over"
            counter_label = f"{char_count:,} / {MAX_TEXT_LENGTH:,} characters (exceeds API limit)"
        elif char_count >= int(MAX_TEXT_LENGTH * 0.9):
            counter_cls += " ew-char-counter--warn"
            counter_label = f"{char_count:,} / {MAX_TEXT_LENGTH:,} characters (approaching limit)"
        else:
            counter_label = f"{char_count:,} / {MAX_TEXT_LENGTH:,} characters"

        st.markdown(f'<div class="{counter_cls}">{counter_label}</div>', unsafe_allow_html=True)

        # Compact wrapping topic chips: 4 initial (Grace, Faith, Healing, Peace) + "+6 more"
        lowered_draft = (text or "").lower()
        topics_expanded = bool(st.session_state.get(EYPI_TOPICS_EXPANDED, False))
        selected_chip_selectors: list[str] = []

        if topics_expanded:
            visible_indices = list(range(len(TOPIC_CHIPS)))
        else:
            visible_indices = list(range(INITIAL_TOPIC_COUNT))
            # Keep any selected hidden topic identifiable after collapse
            for idx in range(INITIAL_TOPIC_COUNT, len(TOPIC_CHIPS)):
                topic_name = TOPIC_CHIPS[idx][0]
                if lowered_draft and topic_name.lower() in lowered_draft:
                    visible_indices.append(idx)

        with st.container(
            horizontal=True,
            wrap=True,
            vertical_alignment="center",
            gap="small",
            key="mfvdex_topic_chips",
        ):
            for idx in visible_indices:
                topic, starter = TOPIC_CHIPS[idx]
                is_selected = bool(lowered_draft) and topic.lower() in lowered_draft
                if is_selected:
                    selected_chip_selectors.append(f".st-key-topic_chip_{idx} button")
                st.button(
                    f"✓ {topic}" if is_selected else topic,
                    key=f"topic_chip_{idx}",
                    width="content",
                    on_click=_on_select_topic,
                    args=(topic, starter),
                )

            hidden_remaining = len(TOPIC_CHIPS) - len(visible_indices)
            if topics_expanded:
                toggle_label = "Fewer topics"
            else:
                toggle_label = f"+{hidden_remaining} more" if hidden_remaining > 0 else "Fewer topics"

            st.button(
                toggle_label,
                key="mfvdex_topics_toggle_btn",
                type="tertiary",
                width="content",
                on_click=_on_toggle_topics,
            )

        if selected_chip_selectors:
            sel = ", ".join(selected_chip_selectors)
            st.markdown(
                f"<style>{sel} {{"
                "background-color: var(--ew-gold-subtle) !important;"
                "border-color: var(--ew-gold) !important;"
                "color: var(--ew-gold) !important;"
                "}</style>",
                unsafe_allow_html=True,
            )

        # Compact control bar: 3 / 6 / 10 preset + Clear + optional Cancel
        with st.container(
            horizontal=True,
            wrap=True,
            vertical_alignment="center",
            horizontal_alignment="distribute",
            gap="small",
            key="mfvdex_composer_controls",
        ):
            selected_count = st.segmented_control(
                "Messages",
                options=list(RESULT_COUNT_PRESETS),
                default=st.session_state[COUNT_KEY],
                format_func=lambda n: f"{n}",
                key="result_count_control",
                label_visibility="collapsed",
            )
            if selected_count is None:
                selected_count = DEFAULT_RESULT_COUNT
            st.session_state[COUNT_KEY] = int(selected_count)

            with st.container(
                horizontal=True,
                wrap=False,
                vertical_alignment="center",
                gap="small",
                key="mfvdex_composer_secondary_actions",
            ):
                if has_existing_results:
                    st.button(
                        "Cancel",
                        key="mfvdex_cancel_edit_btn",
                        width="content",
                        on_click=_on_cancel_edit,
                    )
                st.button(
                    "Clear",
                    key="clear_reflection_btn",
                    width="content",
                    disabled=not bool(text) and "last_result" not in st.session_state,
                    on_click=_on_clear_reflection,
                )

        # Primary gold discovery CTA
        is_too_long = char_count > MAX_TEXT_LENGTH
        is_empty = not bool(text.strip())
        submitted = st.button(
            "Find messages",
            key="discover_submit_btn",
            type="primary",
            width="stretch",
            disabled=is_empty or is_too_long,
            on_click=on_submit,
        )

        if char_count > MAX_TEXT_LENGTH:
            st.warning(
                f"Please shorten your reflection to {MAX_TEXT_LENGTH:,} characters or fewer "
                f"(currently {char_count:,})."
            )

        # Example reflection prompts behind a labelled disclosure
        with st.expander("Try an example reflection", expanded=False):
            for ex_idx, prompt_text in enumerate(EXAMPLE_PROMPTS):
                with st.container(
                    horizontal=True,
                    wrap=False,
                    vertical_alignment="center",
                    horizontal_alignment="distribute",
                    gap="small",
                    key=f"mfvdex_example_row_{ex_idx}",
                ):
                    st.caption(f'"{prompt_text}"')
                    st.button(
                        "Use",
                        key=f"example_prompt_{ex_idx}",
                        width="content",
                        on_click=_on_select_example,
                        args=(prompt_text,),
                    )

    return text, st.session_state[COUNT_KEY], submitted
