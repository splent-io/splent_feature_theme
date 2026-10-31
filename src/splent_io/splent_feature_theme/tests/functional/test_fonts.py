"""The public shell's face: Inter served by the theme, another stylesheet a
product names, or none.

font_url defaults to theme:inter, which draws the stylesheet the theme
builds from @fontsource-variable/inter (feature_style), so no page asks
Google Fonts for it. A font_url "<feature>:<entry>" draws that feature's
entry the same way, which is how a skin serves its own faces. A product or a
skin that names a stylesheet's address in font_url gets that one, and an
empty font_url loads no web font. The tokens are the app's own (THEME_TOKENS
over DEFAULT_TOKENS), so each test sets them for itself.
"""

import re

import pytest
from flask import render_template

from splent_io.splent_feature_theme.tokens import (
    DEFAULT_TOKENS,
    SELF_HOSTED_INTER,
    font_entry,
)


@pytest.fixture
def tokens(test_app, monkeypatch):
    def set_tokens(**values):
        monkeypatch.setitem(test_app.config, "THEME_TOKENS", values)

    return set_tokens


def _page(test_app) -> str:
    with test_app.test_request_context("/"):
        return render_template("public_base.html")


def _font_links(html: str) -> list[str]:
    head = html.split("</head>", 1)[0]
    return [
        href
        for href in re.findall(r'<link rel="stylesheet" href="([^"]+)"', head)
        if "font" in href or "/theme/dist/" in href
    ]


def test_the_default_face_is_inter_from_the_theme(test_app, tokens):
    tokens()
    assert DEFAULT_TOKENS["font_url"] == SELF_HOSTED_INTER
    html = _page(test_app)
    (href,) = _font_links(html)
    assert href.startswith("/theme/dist/fonts.css?v=")
    assert "fonts.googleapis.com" not in html
    assert "fonts.gstatic.com" not in html


def test_the_theme_serves_its_face_and_the_font_licence(test_app, test_client, tokens):
    tokens()
    (href,) = _font_links(_page(test_app))
    css = test_client.get(href)
    assert css.status_code == 200
    sheet = css.get_data(as_text=True)
    assert sheet.count("font-family: 'Inter'") == 28
    for weight in (400, 500, 600, 700):
        assert f"font-weight: {weight};" in sheet
    fonts = sorted(set(re.findall(r"url\(([^)]+\.woff2)\)", sheet)))
    assert len(fonts) == 7
    font = test_client.get("/theme/dist/" + fonts[0].strip("\"'"))
    assert font.status_code == 200 and font.mimetype == "font/woff2"
    licence = test_client.get("/theme/dist/assets/inter.LICENSE.txt")
    assert "SIL Open Font License" in licence.get_data(as_text=True)


def test_a_feature_entry_draws_that_features_bundle(test_app, tokens):
    tokens(font_url="theme:fonts")
    html = _page(test_app)
    (href,) = _font_links(html)
    assert href.startswith("/theme/dist/fonts.css?v=")
    assert 'href="theme:fonts"' not in html


def test_an_entry_of_a_feature_the_product_lacks_draws_nothing(test_app, tokens):
    tokens(font_url="skin_nowhere:fonts")
    html = _page(test_app)
    assert _font_links(html) == []
    assert "skin_nowhere" not in html


def test_what_font_url_reads_as_a_feature_entry():
    assert font_entry(SELF_HOSTED_INTER) == ("theme", "fonts")
    assert font_entry("skin_arcade:fonts") == ("skin_arcade", "fonts")
    for address in (
        "https://fonts.example.org/css2?family=Roboto",
        "//fonts.example.org/css2",
        "/static/fonts.css",
        "Skin:fonts",
        "skin_arcade:fonts:extra",
        "",
        None,
    ):
        assert font_entry(address) is None


def test_a_stylesheet_the_product_names_replaces_it(test_app, tokens):
    tokens(font_url="https://fonts.example.org/css2?family=Roboto")
    assert _font_links(_page(test_app)) == [
        "https://fonts.example.org/css2?family=Roboto"
    ]


def test_an_empty_font_url_loads_no_web_font(test_app, tokens):
    tokens(font_url="")
    assert _font_links(_page(test_app)) == []
