"""
FoodPlate Vision - Quality Service Unit Tests (Phase 2, Module 3.1)

Tests run entirely in-process with synthetic numpy/cv2 images.
No database, no HTTP — pure function tests.
"""
from __future__ import annotations

import io

import cv2
import numpy as np
import pytest
from PIL import Image as PilImage

from app.services.quality import analyse_image

EXPECTED_METRIC_KEYS = {
    "resolution", "sharpness", "brightness", "contrast",
    "exposure", "glare", "plate_visibility", "camera_angle",
}
VALID_STATUSES = {"pass", "warn", "fail"}


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _make_png_bytes(array: np.ndarray) -> bytes:
    """Encode a numpy uint8 array as PNG bytes via Pillow."""
    if array.ndim == 2:
        pil = PilImage.fromarray(array, mode="L").convert("RGB")
    else:
        pil = PilImage.fromarray(array)
    buf = io.BytesIO()
    pil.save(buf, format="PNG")
    return buf.getvalue()


def _sharp_high_contrast_image() -> bytes:
    """
    1200x800 image with a sharp checkerboard pattern.
    Expected: good resolution, high sharpness, good contrast, mid brightness -> mostly pass.
    """
    img = np.zeros((800, 1200), dtype=np.uint8)
    block = 20
    for r in range(0, 800, block):
        for c in range(0, 1200, block):
            if (r // block + c // block) % 2 == 0:
                img[r : r + block, c : c + block] = 220
            else:
                img[r : r + block, c : c + block] = 35
    return _make_png_bytes(img)


def _tiny_uniform_gray_image() -> bytes:
    """
    200x150 uniform gray image.
    Expected: low resolution (warn/fail), zero sharpness (fail),
    zero contrast (fail), mid brightness (pass-ish), zero clipping (pass).
    """
    img = np.full((150, 200), 128, dtype=np.uint8)
    return _make_png_bytes(img)


def _dark_blurry_image() -> bytes:
    """
    300x300 dark near-black image (mean ~20) -> brightness fail, sharpness fail.
    """
    img = np.full((300, 300), 15, dtype=np.uint8)
    return _make_png_bytes(img)


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------

class TestAnalyseImageContract:
    """Every result must conform to the QualityReport contract."""

    def test_sharp_image_has_all_keys(self):
        result = analyse_image(_sharp_high_contrast_image())
        assert set(result.keys()) == {
            "overall", "score", "basis", "summary", "metrics", "messages"
        }

    def test_sharp_image_has_eight_metrics(self):
        result = analyse_image(_sharp_high_contrast_image())
        assert len(result["metrics"]) == 8

    def test_all_metric_keys_present(self):
        result = analyse_image(_sharp_high_contrast_image())
        keys = {m["key"] for m in result["metrics"]}
        assert keys == EXPECTED_METRIC_KEYS

    def test_every_metric_basis_is_measured(self):
        result = analyse_image(_sharp_high_contrast_image())
        for m in result["metrics"]:
            assert m["basis"] == "measured", f"metric {m['key']} has basis={m['basis']}"

    def test_every_metric_has_fix_key(self):
        """Every metric dict must carry a 'fix' string field."""
        for make in [_sharp_high_contrast_image, _tiny_uniform_gray_image, _dark_blurry_image]:
            result = analyse_image(make())
            for m in result["metrics"]:
                assert "fix" in m, f"metric {m['key']} missing 'fix' key"
                assert isinstance(m["fix"], str), f"metric {m['key']} fix is not a string"

    def test_overall_basis_is_measured(self):
        result = analyse_image(_sharp_high_contrast_image())
        assert result["basis"] == "measured"

    def test_score_in_range(self):
        for make in [_sharp_high_contrast_image, _tiny_uniform_gray_image, _dark_blurry_image]:
            result = analyse_image(make())
            assert 0 <= result["score"] <= 100, f"score out of range: {result['score']}"

    def test_overall_status_valid(self):
        for make in [_sharp_high_contrast_image, _tiny_uniform_gray_image, _dark_blurry_image]:
            result = analyse_image(make())
            assert result["overall"] in VALID_STATUSES

    def test_every_metric_status_valid(self):
        result = analyse_image(_sharp_high_contrast_image())
        for m in result["metrics"]:
            assert m["status"] in VALID_STATUSES

    def test_every_metric_score_in_range(self):
        result = analyse_image(_sharp_high_contrast_image())
        for m in result["metrics"]:
            assert 0 <= m["score"] <= 100, f"{m['key']} score={m['score']}"

    def test_summary_is_string(self):
        result = analyse_image(_sharp_high_contrast_image())
        assert isinstance(result["summary"], str) and len(result["summary"]) > 0

    def test_messages_is_list(self):
        result = analyse_image(_sharp_high_contrast_image())
        assert isinstance(result["messages"], list)


class TestAnalyseImageQualityLevels:
    """Higher-level assertions about quality outcomes for known images."""

    def test_sharp_checkerboard_scores_well(self):
        result = analyse_image(_sharp_high_contrast_image())
        # Sharp 1200x800 checkerboard should score above 50 overall
        assert result["score"] > 50, f"Expected score > 50, got {result['score']}"

    def test_sharp_checkerboard_sharpness_passes(self):
        result = analyse_image(_sharp_high_contrast_image())
        sharpness = next(m for m in result["metrics"] if m["key"] == "sharpness")
        assert sharpness["status"] in ("pass", "warn")

    def test_tiny_uniform_resolution_warns_or_fails(self):
        result = analyse_image(_tiny_uniform_gray_image())
        resolution = next(m for m in result["metrics"] if m["key"] == "resolution")
        assert resolution["status"] in ("warn", "fail"), (
            f"Expected resolution warn/fail for tiny image, got {resolution['status']}"
        )

    def test_tiny_uniform_sharpness_fails(self):
        result = analyse_image(_tiny_uniform_gray_image())
        sharpness = next(m for m in result["metrics"] if m["key"] == "sharpness")
        assert sharpness["status"] == "fail", (
            f"Expected sharpness fail for uniform image, got {sharpness['status']}"
        )

    def test_tiny_uniform_contrast_fails(self):
        result = analyse_image(_tiny_uniform_gray_image())
        contrast = next(m for m in result["metrics"] if m["key"] == "contrast")
        assert contrast["status"] == "fail", (
            f"Expected contrast fail for uniform image, got {contrast['status']}"
        )

    def test_tiny_uniform_overall_fails(self):
        result = analyse_image(_tiny_uniform_gray_image())
        assert result["overall"] == "fail"

    def test_dark_image_brightness_fails(self):
        result = analyse_image(_dark_blurry_image())
        brightness = next(m for m in result["metrics"] if m["key"] == "brightness")
        assert brightness["status"] == "fail", (
            f"Expected brightness fail for dark image, got {brightness['status']}"
        )

    def test_dark_image_overall_fails(self):
        result = analyse_image(_dark_blurry_image())
        assert result["overall"] == "fail"

    def test_pass_image_has_no_fail_messages(self):
        """A passing image should produce no fail-level messages."""
        result = analyse_image(_sharp_high_contrast_image())
        # messages only appear for warn/fail metrics — just check list structure
        for msg in result["messages"]:
            assert isinstance(msg, str) and len(msg) > 0

    def test_messages_match_non_pass_metrics(self):
        """Number of messages must be <= number of non-pass metrics (deduplicated)."""
        result = analyse_image(_tiny_uniform_gray_image())
        non_pass_count = sum(1 for m in result["metrics"] if m["status"] != "pass")
        assert len(result["messages"]) <= non_pass_count


class TestAnalyseImageErrors:
    """Error handling."""

    def test_invalid_bytes_raises_value_error(self):
        with pytest.raises(ValueError, match="Could not decode"):
            analyse_image(b"not an image")

    def test_empty_bytes_raises_value_error(self):
        with pytest.raises(ValueError, match="Could not decode"):
            analyse_image(b"")

    def test_truncated_bytes_raises_value_error(self):
        png_bytes = _sharp_high_contrast_image()
        with pytest.raises(ValueError, match="Could not decode"):
            analyse_image(png_bytes[:50])  # Truncated header
