"""Shared constants, topic presets, example prompts, and pure URL/text helpers."""
from __future__ import annotations

import re

from engine import MAX_TEXT_LENGTH

RESULT_COUNT_PRESETS: tuple[int, ...] = (3, 6, 10)
DEFAULT_RESULT_COUNT: int = 6

TOPIC_CHIPS: tuple[tuple[str, str], ...] = (
    ("Grace", "Learning to rest in God's grace and unmerited favor"),
    ("Faith", "Strengthening my faith and trusting God in uncertain times"),
    ("Healing", "Praying for healing, comfort, and renewal in my life"),
    ("Peace", "Seeking peace and calm for an anxious heart"),
    ("Restoration", "Believing God for restoration and a fresh beginning"),
    ("God's Love", "Being reminded of God's unconditional love for me"),
    ("Forgiveness", "Walking in forgiveness and letting go of past hurt"),
    ("Wisdom", "Asking God for wisdom, clarity, and guidance for my decisions"),
    ("Purpose", "Discovering my purpose and calling in this season"),
    ("Spiritual Growth", "Growing deeper in my walk and relationship with God"),
)

EXAMPLE_PROMPTS: tuple[str, ...] = (
    "I feel weary and discouraged about my future, and I need encouragement to keep trusting God.",
    "I am anxious about a big decision ahead and want to hear a message on peace and wisdom.",
    "I want to understand God's grace more deeply and let go of guilt from my past.",
)

STANDARD_MODE = "Standard"
TECHNICAL_MODE = "Technical"
MODE_OPTIONS: tuple[str, str] = (STANDARD_MODE, TECHNICAL_MODE)

_YOUTUBE_ID_RE = re.compile(r"^[A-Za-z0-9_-]{11}$")


def is_valid_youtube_id(video_id: str | None) -> bool:
    """Return True if video_id matches YouTube's 11-character ID format."""
    return isinstance(video_id, str) and bool(_YOUTUBE_ID_RE.match(video_id))


def youtube_watch_url(video_id: str) -> str:
    """Construct a canonical YouTube watch URL from a validated video ID."""
    if not is_valid_youtube_id(video_id):
        return "https://www.youtube.com/"
    return f"https://www.youtube.com/watch?v={video_id}"


def youtube_thumbnail_url(video_id: str) -> str | None:
    """Construct a standard YouTube hqdefault thumbnail URL from a video ID."""
    if not is_valid_youtube_id(video_id):
        return None
    return f"https://i.ytimg.com/vi/{video_id}/hqdefault.jpg"


def apply_topic_to_reflection(
    current_text: str,
    topic: str,
    starter_phrase: str | None = None,
    max_length: int = MAX_TEXT_LENGTH,
) -> str:
    """Populate or gently assist the reflection text using a selected topic chip.

    Does not submit any request; simply returns the updated draft string.
    """
    cleaned = (current_text or "").strip()
    if not cleaned:
        draft = starter_phrase or topic
        return draft[:max_length]

    if topic.lower() in cleaned.lower():
        return cleaned[:max_length]

    separator = " " if cleaned.endswith((".", "!", "?", ",", ";")) else ", "
    addition = f"{separator}{topic.lower()}" if separator == ", " else f" Also thinking about {topic.lower()}."
    combined = f"{cleaned}{addition}"
    if len(combined) > max_length:
        return cleaned[:max_length]
    return combined
