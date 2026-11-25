"""The contrast the Appearance editor works out for what a reader reads in
the brand's colours (UXA-66)."""

import pytest

from splent_io.splent_feature_theme.appearance import contrast, contrast_problems


def test_black_on_white_is_the_most_there_is():
    assert contrast("#000000", "#ffffff") == pytest.approx(21.0)
    assert contrast("#ffffff", "#ffffff") == pytest.approx(1.0)


def test_a_short_hex_counts_and_a_word_does_not():
    assert contrast("#000", "#fff") == pytest.approx(21.0)
    assert contrast("red", "#ffffff") is None


def test_the_old_blue_is_too_faint_for_white_text_and_the_new_one_is_not():
    # A bright blue (#1b84ff) under white button text, and a darker one
    # (#0b6fe0) that reads (UXA-02).
    values = {
        "brand_text": "#071437",
        "brand_heading": "#071437",
        "brand_bg": "#ffffff",
        "brand_surface": "#f9f9f9",
    }
    old = dict(values, brand_primary="#1b84ff")
    new = dict(values, brand_primary="#0b6fe0")

    assert [what for what, _ in contrast_problems(old)] == [
        "White on the primary colour, as on buttons",
        "The primary colour on the background, as links",
    ]
    assert contrast_problems(new) == []
