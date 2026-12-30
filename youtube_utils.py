"""Centralized, dependency-free YouTube video ID and URL validation utilities.

Pure Python standard-library helpers shared across the UI and offline index builder.
Does not import Streamlit, ML models, or perform any network requests.
"""
from __future__ import annotations

from dataclasses import dataclass
import re
from urllib.parse import parse_qs, urlsplit

MAX_YOUTUBE_URL_LENGTH: int = 2048

_YOUTUBE_ID_RE = re.compile(r"^[A-Za-z0-9_-]{11}$", re.ASCII)

_STANDARD_YOUTUBE_HOSTS: frozenset[str] = frozenset(
    {
        "youtube.com",
        "www.youtube.com",
        "m.youtube.com",
        "music.youtube.com",
    }
)

_SHORT_YOUTUBE_HOSTS: frozenset[str] = frozenset(
    {
        "youtu.be",
        "www.youtu.be",
    }
)

ALLOWED_YOUTUBE_HOSTS: frozenset[str] = _STANDARD_YOUTUBE_HOSTS | _SHORT_YOUTUBE_HOSTS
ALLOWED_URL_SCHEMES: frozenset[str] = frozenset({"http", "https"})

ERR_INVALID_LINK = "Please enter a valid YouTube video link."
ERR_INDIVIDUAL_VIDEO_REQUIRED = "Please paste a link to an individual YouTube video."
ERR_LINK_TOO_LONG = "This link is too long. Please paste a standard YouTube video link."


@dataclass(frozen=True)
class YouTubeURLValidationResult:
    """Structured result for YouTube URL validation and normalization."""

    ok: bool
    video_id: str | None = None
    canonical_url: str | None = None
    error_code: str | None = None
    error_message: str | None = None


def is_valid_youtube_id(video_id: str | None) -> bool:
    """Return True if video_id matches YouTube's exact 11-character ASCII ID format."""
    return isinstance(video_id, str) and bool(_YOUTUBE_ID_RE.fullmatch(video_id))


def youtube_watch_url(video_id: str) -> str:
    """Construct a canonical HTTPS YouTube watch URL from a validated video ID.

    Raises ValueError if video_id is not a valid 11-character YouTube ID so an
    invalid ID can never silently resolve to a generic YouTube homepage URL.
    """
    if not is_valid_youtube_id(video_id):
        raise ValueError("Invalid YouTube video ID")
    return f"https://www.youtube.com/watch?v={video_id}"


def youtube_thumbnail_url(video_id: str) -> str | None:
    """Construct a standard YouTube hqdefault thumbnail URL from a validated video ID."""
    if not is_valid_youtube_id(video_id):
        return None
    return f"https://i.ytimg.com/vi/{video_id}/hqdefault.jpg"


def _reject(code: str, message: str = ERR_INVALID_LINK) -> YouTubeURLValidationResult:
    return YouTubeURLValidationResult(
        ok=False,
        video_id=None,
        canonical_url=None,
        error_code=code,
        error_message=message,
    )


def validate_youtube_url(url: str | None) -> YouTubeURLValidationResult:
    """Validate and normalize a YouTube video URL without network requests.

    Supported formats:
    - https://www.youtube.com/watch?v=VIDEO_ID
    - https://youtube.com/watch?v=VIDEO_ID
    - https://m.youtube.com/watch?v=VIDEO_ID
    - https://music.youtube.com/watch?v=VIDEO_ID
    - https://youtu.be/VIDEO_ID
    - https://www.youtube.com/shorts/VIDEO_ID
    - https://www.youtube.com/live/VIDEO_ID
    - https://www.youtube.com/embed/VIDEO_ID

    Normal sharing parameters (si, t, feature, list, index, start) are tolerated;
    timestamps and playlist parameters are discarded in the canonical watch URL.
    """
    if not isinstance(url, str):
        return _reject("empty", ERR_INVALID_LINK)

    trimmed = url.strip()
    if not trimmed:
        return _reject("empty", ERR_INVALID_LINK)

    if len(trimmed) > MAX_YOUTUBE_URL_LENGTH:
        return _reject("too_long", ERR_LINK_TOO_LONG)

    # Reject raw HTML, iframe markup, or embedded whitespace/control characters.
    if "<" in trimmed or ">" in trimmed or any(ch.isspace() or ord(ch) < 32 for ch in trimmed):
        return _reject("invalid_markup", ERR_INVALID_LINK)

    try:
        parsed = urlsplit(trimmed)
    except ValueError:
        return _reject("malformed_url", ERR_INVALID_LINK)

    scheme = (parsed.scheme or "").lower()
    if scheme not in ALLOWED_URL_SCHEMES:
        return _reject("unsupported_scheme", ERR_INVALID_LINK)

    if parsed.username is not None or parsed.password is not None:
        return _reject("credentials_not_allowed", ERR_INVALID_LINK)

    try:
        port = parsed.port
    except ValueError:
        return _reject("invalid_port", ERR_INVALID_LINK)

    if port is not None:
        return _reject("port_not_allowed", ERR_INVALID_LINK)

    host = (parsed.hostname or "").lower()
    if host not in ALLOWED_YOUTUBE_HOSTS:
        return _reject("unsupported_domain", ERR_INVALID_LINK)

    parts = [segment for segment in parsed.path.split("/") if segment]
    query = parse_qs(parsed.query, keep_blank_values=True)
    v_values = [val for val in query.get("v", []) if val != ""]

    candidate: str | None = None

    if host in _STANDARD_YOUTUBE_HOSTS:
        if parts == ["watch"]:
            if not v_values:
                if "list" in query:
                    return _reject("playlist_only", ERR_INDIVIDUAL_VIDEO_REQUIRED)
                return _reject("missing_video_id", ERR_INVALID_LINK)
            if len(set(v_values)) > 1:
                return _reject("conflicting_video_ids", ERR_INVALID_LINK)
            candidate = v_values[0]
        elif parts and parts[0] in {"shorts", "live", "embed"}:
            if len(parts) != 2:
                return _reject("missing_video_id", ERR_INVALID_LINK)
            candidate = parts[1]
            if v_values and any(val != candidate for val in v_values):
                return _reject("conflicting_video_ids", ERR_INVALID_LINK)
        elif parts and (
            parts[0] in {"playlist", "channel", "c", "user", "results"}
            or parts[0].startswith("@")
        ):
            return _reject("non_video_url", ERR_INDIVIDUAL_VIDEO_REQUIRED)
        else:
            return _reject("unsupported_path", ERR_INVALID_LINK)
    elif host in _SHORT_YOUTUBE_HOSTS:
        if len(parts) != 1:
            return _reject("missing_video_id", ERR_INVALID_LINK)
        candidate = parts[0]
        if v_values and any(val != candidate for val in v_values):
            return _reject("conflicting_video_ids", ERR_INVALID_LINK)

    if not is_valid_youtube_id(candidate):
        return _reject("invalid_video_id", ERR_INVALID_LINK)

    assert candidate is not None
    return YouTubeURLValidationResult(
        ok=True,
        video_id=candidate,
        canonical_url=youtube_watch_url(candidate),
        error_code=None,
        error_message=None,
    )


def extract_youtube_video_id(url: str | None) -> str | None:
    """Return a validated 11-character YouTube video ID from a URL, or None."""
    result = validate_youtube_url(url)
    return result.video_id if result.ok else None


def normalize_youtube_url(url: str | None) -> str | None:
    """Return a canonical HTTPS YouTube watch URL from a valid input URL, or None."""
    result = validate_youtube_url(url)
    return result.canonical_url if result.ok else None
