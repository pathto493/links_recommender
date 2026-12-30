"""Bounded unit tests for centralized YouTube URL validation and normalization (EYPI 1.0.1)."""
from __future__ import annotations

import subprocess
import sys
import unittest

from youtube_utils import (
    ERR_INDIVIDUAL_VIDEO_REQUIRED,
    ERR_INVALID_LINK,
    MAX_YOUTUBE_URL_LENGTH,
    extract_youtube_video_id,
    is_valid_youtube_id,
    normalize_youtube_url,
    validate_youtube_url,
    youtube_thumbnail_url,
    youtube_watch_url,
)

VALID_ID = "dQw4w9WgXcQ"
OTHER_VALID_ID = "aB3_dE6-gH9"
CANONICAL = f"https://www.youtube.com/watch?v={VALID_ID}"


class TestYouTubeUtils(unittest.TestCase):
    """Covers all 30 required URL validation and normalization test cases."""

    # 01-12: Accepted URL formats and normalization
    def test_01_standard_watch_link(self) -> None:
        res = validate_youtube_url(f"https://www.youtube.com/watch?v={VALID_ID}")
        self.assertTrue(res.ok)
        self.assertEqual(res.video_id, VALID_ID)
        self.assertEqual(res.canonical_url, CANONICAL)

    def test_02_mobile_watch_link(self) -> None:
        self.assertEqual(
            normalize_youtube_url(f"https://m.youtube.com/watch?v={VALID_ID}"),
            CANONICAL,
        )

    def test_03_youtube_music_link(self) -> None:
        self.assertEqual(
            normalize_youtube_url(f"https://music.youtube.com/watch?v={VALID_ID}"),
            CANONICAL,
        )

    def test_04_shortened_youtu_be_link(self) -> None:
        self.assertEqual(
            normalize_youtube_url(f"https://youtu.be/{VALID_ID}"),
            CANONICAL,
        )

    def test_05_youtube_shorts_link(self) -> None:
        self.assertEqual(
            normalize_youtube_url(f"https://www.youtube.com/shorts/{VALID_ID}"),
            CANONICAL,
        )

    def test_06_youtube_live_link(self) -> None:
        self.assertEqual(
            normalize_youtube_url(f"https://www.youtube.com/live/{VALID_ID}"),
            CANONICAL,
        )

    def test_07_youtube_embed_link(self) -> None:
        self.assertEqual(
            normalize_youtube_url(f"https://www.youtube.com/embed/{VALID_ID}"),
            CANONICAL,
        )

    def test_08_url_with_sharing_parameters(self) -> None:
        url = f"https://youtu.be/{VALID_ID}?si=abcdef123456&feature=shared"
        self.assertEqual(normalize_youtube_url(url), CANONICAL)

    def test_09_url_with_timestamp_discarded_in_canonical(self) -> None:
        url = f"https://www.youtube.com/watch?v={VALID_ID}&t=95s&start=95"
        self.assertEqual(normalize_youtube_url(url), CANONICAL)

    def test_10_url_with_video_and_playlist_parameters(self) -> None:
        url = f"https://www.youtube.com/watch?v={VALID_ID}&list=PL1234567890&index=3"
        self.assertEqual(normalize_youtube_url(url), CANONICAL)

    def test_11_surrounding_whitespace(self) -> None:
        url = f"   https://youtube.com/watch?v={VALID_ID} \t\n "
        self.assertEqual(normalize_youtube_url(url), CANONICAL)

    def test_12_hostname_case_normalization(self) -> None:
        url = f"HTTPS://WWW.YouTube.COM/watch?v={VALID_ID}"
        self.assertEqual(normalize_youtube_url(url), CANONICAL)

    # 13-29: Rejected URL formats and security checks
    def test_13_empty_and_whitespace_input(self) -> None:
        for bad in ("", "   ", "\n\t", None):
            res = validate_youtube_url(bad)
            self.assertFalse(res.ok)
            self.assertIsNone(res.video_id)
            self.assertIsNone(res.canonical_url)
            self.assertEqual(res.error_message, ERR_INVALID_LINK)

    def test_14_missing_video_id(self) -> None:
        for bad in (
            "https://www.youtube.com/watch",
            "https://www.youtube.com/watch?v=",
            "https://www.youtube.com/shorts/",
            "https://youtu.be/",
        ):
            self.assertIsNone(extract_youtube_video_id(bad))

    def test_15_invalid_id_length(self) -> None:
        self.assertFalse(is_valid_youtube_id("short123"))
        self.assertFalse(is_valid_youtube_id("waytoolongvideo123"))
        self.assertIsNone(extract_youtube_video_id("https://youtu.be/short123"))
        self.assertIsNone(extract_youtube_video_id("https://youtu.be/waytoolong12"))

    def test_16_invalid_id_character(self) -> None:
        self.assertFalse(is_valid_youtube_id("dQw4w9WgXc$"))
        self.assertIsNone(extract_youtube_video_id("https://youtu.be/dQw4w9WgXc$"))

    def test_17_unsupported_domain(self) -> None:
        for bad in (
            f"https://vimeo.com/{VALID_ID}",
            f"https://example.com/watch?v={VALID_ID}",
            f"https://evil-youtube.com/watch?v={VALID_ID}",
        ):
            res = validate_youtube_url(bad)
            self.assertFalse(res.ok)
            self.assertEqual(res.error_code, "unsupported_domain")

    def test_18_deceptive_hostname_suffix(self) -> None:
        res = validate_youtube_url(f"https://youtube.com.example.com/watch?v={VALID_ID}")
        self.assertFalse(res.ok)
        self.assertEqual(res.error_code, "unsupported_domain")

    def test_19_channel_only_url(self) -> None:
        for bad in (
            "https://www.youtube.com/@eagleswing",
            "https://www.youtube.com/channel/UC1234567890abcdef",
            "https://www.youtube.com/c/EaglesWing",
        ):
            res = validate_youtube_url(bad)
            self.assertFalse(res.ok)
            self.assertEqual(res.error_message, ERR_INDIVIDUAL_VIDEO_REQUIRED)

    def test_20_playlist_only_url(self) -> None:
        for bad in (
            "https://www.youtube.com/playlist?list=PL1234567890",
            "https://www.youtube.com/watch?list=PL1234567890",
        ):
            res = validate_youtube_url(bad)
            self.assertFalse(res.ok)
            self.assertEqual(res.error_message, ERR_INDIVIDUAL_VIDEO_REQUIRED)

    def test_21_search_url(self) -> None:
        res = validate_youtube_url("https://www.youtube.com/results?search_query=grace")
        self.assertFalse(res.ok)
        self.assertEqual(res.error_message, ERR_INDIVIDUAL_VIDEO_REQUIRED)

    def test_22_raw_iframe_and_html_markup(self) -> None:
        iframe = f'<iframe src="https://www.youtube.com/embed/{VALID_ID}"></iframe>'
        res = validate_youtube_url(iframe)
        self.assertFalse(res.ok)
        self.assertEqual(res.error_code, "invalid_markup")

    def test_23_javascript_scheme(self) -> None:
        res = validate_youtube_url("javascript:alert(1)")
        self.assertFalse(res.ok)
        self.assertEqual(res.error_code, "unsupported_scheme")

    def test_24_data_scheme(self) -> None:
        res = validate_youtube_url("data:text/html,<script>alert(1)</script>")
        self.assertFalse(res.ok)

    def test_25_file_scheme(self) -> None:
        res = validate_youtube_url(f"file:///etc/passwd?v={VALID_ID}")
        self.assertFalse(res.ok)
        self.assertEqual(res.error_code, "unsupported_scheme")

    def test_26_url_containing_credentials_or_port(self) -> None:
        cred_url = f"https://user:pass@www.youtube.com/watch?v={VALID_ID}"
        port_url = f"https://www.youtube.com:8443/watch?v={VALID_ID}"
        self.assertFalse(validate_youtube_url(cred_url).ok)
        self.assertFalse(validate_youtube_url(port_url).ok)

    def test_27_non_ascii_lookalike_video_id(self) -> None:
        # Cyrillic 'а' (U+0430) in place of ASCII 'a'
        cyrillic_id = "\u0430B3_dE6-gH9"
        self.assertEqual(len(cyrillic_id), 11)
        self.assertFalse(is_valid_youtube_id(cyrillic_id))
        self.assertIsNone(extract_youtube_video_id(f"https://youtu.be/{cyrillic_id}"))

    def test_28_conflicting_video_ids(self) -> None:
        conflict_watch = (
            f"https://www.youtube.com/watch?v={VALID_ID}&v={OTHER_VALID_ID}"
        )
        conflict_short = f"https://youtu.be/{VALID_ID}?v={OTHER_VALID_ID}"
        self.assertFalse(validate_youtube_url(conflict_watch).ok)
        self.assertFalse(validate_youtube_url(conflict_short).ok)

    def test_29_excessive_input_length(self) -> None:
        long_url = (
            f"https://www.youtube.com/watch?v={VALID_ID}&pad="
            + "a" * MAX_YOUTUBE_URL_LENGTH
        )
        res = validate_youtube_url(long_url)
        self.assertFalse(res.ok)
        self.assertEqual(res.error_code, "too_long")

    def test_30_canonical_url_and_invalid_id_guard(self) -> None:
        self.assertEqual(youtube_watch_url(VALID_ID), CANONICAL)
        self.assertEqual(
            youtube_thumbnail_url(VALID_ID),
            f"https://i.ytimg.com/vi/{VALID_ID}/hqdefault.jpg",
        )
        with self.assertRaises(ValueError):
            youtube_watch_url("not-valid")
        self.assertIsNone(youtube_thumbnail_url("not-valid"))

    def test_youtube_utils_does_not_import_streamlit_or_ml(self) -> None:
        proc = subprocess.run(
            [
                sys.executable,
                "-c",
                "import sys, youtube_utils; "
                "assert 'streamlit' not in sys.modules; "
                "assert 'sentence_transformers' not in sys.modules; "
                "assert 'torch' not in sys.modules",
            ],
            check=False,
            capture_output=True,
            text=True,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)


if __name__ == "__main__":
    unittest.main()
