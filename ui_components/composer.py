"""Reflection composer, spiritual topic chips, example prompts, and count presets."""
from __future__ import annotations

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
    on_reflection_cleared,
)

REFLECTION_KEY = "reflection_input"
COUNT_KEY = "result_count_preset"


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


def _on_clear_reflection() -> None:
    st.session_state[REFLECTION_KEY] = ""
    st.session_state.pop("last_result", None)
    st.session_state.pop("last_metrics", None)
    st.session_state.pop("last_error", None)
    on_reflection_cleared(st.session_state)


def render_composer() -> tuple[str, int, bool]:
    """Render the reflection input composer and return (text, top_k, submitted)."""
    if REFLECTION_KEY not in st.session_state:
        st.session_state[REFLECTION_KEY] = str(
            st.session_state.get(EYPI_REFLECTION_DRAFT, "")
        )
    if COUNT_KEY not in st.session_state:
        st.session_state[COUNT_KEY] = DEFAULT_RESULT_COUNT

    with st.container(border=True):
        text = st.text_area(
            "What's on your heart?",
            key=REFLECTION_KEY,
            height=112,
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

        # Quick-select spiritual topic chips (populates/assists without auto-submitting)
        st.markdown('<div class="ew-section-label">Quick-select topics</div>', unsafe_allow_html=True)
        lowered_draft = (text or "").lower()
        selected_chip_selectors: list[str] = []

        chip_cols_row1 = st.columns(5)
        for idx, (topic, starter) in enumerate(TOPIC_CHIPS[:5]):
            is_selected = bool(lowered_draft) and topic.lower() in lowered_draft
            if is_selected:
                selected_chip_selectors.append(f".st-key-topic_chip_{idx} button")
            with chip_cols_row1[idx]:
                st.button(
                    f"✓ {topic}" if is_selected else topic,
                    key=f"topic_chip_{idx}",
                    width="stretch",
                    on_click=_on_select_topic,
                    args=(topic, starter),
                )

        chip_cols_row2 = st.columns(5)
        for idx, (topic, starter) in enumerate(TOPIC_CHIPS[5:10], start=5):
            is_selected = bool(lowered_draft) and topic.lower() in lowered_draft
            if is_selected:
                selected_chip_selectors.append(f".st-key-topic_chip_{idx} button")
            with chip_cols_row2[idx - 5]:
                st.button(
                    f"✓ {topic}" if is_selected else topic,
                    key=f"topic_chip_{idx}",
                    width="stretch",
                    on_click=_on_select_topic,
                    args=(topic, starter),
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

        # Example reflection prompts
        with st.expander("Need inspiration? Try an example reflection", expanded=False):
            for ex_idx, prompt_text in enumerate(EXAMPLE_PROMPTS):
                ex_col_text, ex_col_btn = st.columns([5, 1], vertical_alignment="center")
                with ex_col_text:
                    st.caption(f'"{prompt_text}"')
                with ex_col_btn:
                    st.button(
                        "Use",
                        key=f"example_prompt_{ex_idx}",
                        width="stretch",
                        on_click=_on_select_example,
                        args=(prompt_text,),
                    )

        st.divider()

        # Controls row: result count preset + Clear + Primary Discovery Action
        ctrl_count, ctrl_spacer, ctrl_clear, ctrl_submit = st.columns(
            [2.4, 1.4, 1.1, 2.1],
            vertical_alignment="center",
        )

        with ctrl_count:
            selected_count = st.segmented_control(
                "Suggestions",
                options=list(RESULT_COUNT_PRESETS),
                default=st.session_state[COUNT_KEY],
                format_func=lambda n: f"{n} videos",
                key="result_count_control",
            )
            if selected_count is None:
                selected_count = DEFAULT_RESULT_COUNT
            st.session_state[COUNT_KEY] = int(selected_count)

        with ctrl_clear:
            st.button(
                "Clear",
                key="clear_reflection_btn",
                width="stretch",
                disabled=not bool(text) and "last_result" not in st.session_state,
                on_click=_on_clear_reflection,
            )

        with ctrl_submit:
            is_too_long = char_count > MAX_TEXT_LENGTH
            is_empty = not bool(text.strip())
            submitted = st.button(
                "Find Matching Videos",
                key="discover_submit_btn",
                type="primary",
                width="stretch",
                disabled=is_empty or is_too_long,
            )

        if char_count > MAX_TEXT_LENGTH:
            st.warning(
                f"Please shorten your reflection to {MAX_TEXT_LENGTH:,} characters or fewer "
                f"(currently {char_count:,})."
            )

    return text, st.session_state[COUNT_KEY], submitted
