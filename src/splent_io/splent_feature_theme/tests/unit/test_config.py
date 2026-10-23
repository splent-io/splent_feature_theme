"""The logo and the design tokens, read from the product's environment.

A product could only set them from Python, in a config.py of its own. Now
they are two lines of [tool.splent.config], and a palette that does not
parse stops the boot instead of leaving the site in the default colours.
"""

import pytest
from flask import Flask

from splent_io.splent_feature_theme.config import inject_config, parse_tokens


@pytest.fixture
def app(monkeypatch):
    for key in ("SITE_LOGO", "THEME_TOKENS"):
        monkeypatch.delenv(key, raising=False)
    return Flask(__name__)


def test_the_logo_comes_from_the_environment(app, monkeypatch):
    monkeypatch.setenv("SITE_LOGO", " media/logos/default.svg ")

    inject_config(app)

    assert app.config["SITE_LOGO"] == "media/logos/default.svg"


def test_the_tokens_come_from_the_environment(app, monkeypatch):
    monkeypatch.setenv("THEME_TOKENS", '{"primary": "#287FB9", "font_url": ""}')

    inject_config(app)

    assert app.config["THEME_TOKENS"] == {"primary": "#287FB9", "font_url": ""}


def test_nothing_set_leaves_the_config_alone(app):
    inject_config(app)

    assert "SITE_LOGO" not in app.config
    assert "THEME_TOKENS" not in app.config


def test_a_product_config_py_wins_over_the_environment(app, monkeypatch):
    monkeypatch.setenv("SITE_LOGO", "media/logos/default.svg")
    monkeypatch.setenv("THEME_TOKENS", '{"primary": "#287FB9"}')
    app.config["SITE_LOGO"] = "img/own.svg"
    app.config["THEME_TOKENS"] = {"primary": "#000000"}

    inject_config(app)

    assert app.config["SITE_LOGO"] == "img/own.svg"
    assert app.config["THEME_TOKENS"] == {"primary": "#000000"}


@pytest.mark.parametrize(
    "raw, says",
    [
        ('{"primary": "#287FB9"', "not valid JSON"),
        ('["#287FB9"]', "must be a JSON object"),
        ('{"primary_color": "#287FB9"}', "primary_color"),
        ('{"radius": 14}', "radius"),
    ],
    ids=["broken", "a list", "a misspelt token", "a number"],
)
def test_tokens_that_do_not_parse_stop_the_boot(app, monkeypatch, raw, says):
    monkeypatch.setenv("THEME_TOKENS", raw)

    with pytest.raises(ValueError, match="THEME_TOKENS") as refused:
        inject_config(app)

    assert says in str(refused.value)


def test_the_refusal_names_the_tokens_there_are():
    with pytest.raises(ValueError) as refused:
        parse_tokens('{"primay": "#287FB9"}')

    assert "primary" in str(refused.value).split("The tokens are", 1)[1]
