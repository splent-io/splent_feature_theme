"""The tokens as the page's CSS: markup, and safe whatever they hold."""

from markupsafe import Markup

from splent_io.splent_feature_theme.tokens import css_value_is_safe, tokens_to_css


def test_the_block_is_markup_for_the_pages_style():
    css = tokens_to_css({"primary": "#1f6feb", "font_body": "'Inter', sans-serif"})
    assert isinstance(css, Markup)
    assert "--brand-primary: #1f6feb;" in css
    assert "--brand-font-body: 'Inter', sans-serif;" in css


def test_a_value_that_could_leave_its_declaration_is_left_out():
    css = tokens_to_css(
        {
            "primary": "red;} body{display:none",
            "accent": "#fff</style><script>alert(1)</script>",
            "bg": "#ffffff",
        }
    )
    assert "display:none" not in css and "<script" not in css
    assert "--brand-bg: #ffffff;" in css


def test_what_a_css_value_may_hold():
    assert css_value_is_safe("rgba(0, 0, 0, .5)")
    assert css_value_is_safe(12)
    assert not css_value_is_safe("a /* b */")
    assert not css_value_is_safe(None)
