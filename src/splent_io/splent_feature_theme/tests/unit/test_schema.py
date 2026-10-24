"""[tool.splent.config_schema] says what config.py and the shell say.

The schema is what product:validate checks a product's value against and
what the framework resolves at boot, which puts every key in app.config.
So every key of [tool.splent.config] is in it, and its defaults are the
values the shell and the Appearance editor fall back to when a key is
missing, which is all an app saw before the boot resolved them.
"""

import tomllib
from pathlib import Path
from types import SimpleNamespace

import pytest

from splent_io.splent_feature_theme.appearance import appearance_defaults

schema = pytest.importorskip("splent_framework.params.schema")

PYPROJECT = Path(__file__).resolve().parents[5] / "pyproject.toml"


@pytest.fixture
def data():
    if not PYPROJECT.is_file():
        pytest.skip("an installed package ships no pyproject.toml")
    with open(PYPROJECT, "rb") as handle:
        return tomllib.load(handle)


@pytest.fixture
def declared(data):
    return schema.read_pyproject("splent_feature_theme", data)


def test_the_schema_can_be_used(declared):
    assert declared.errors == []


def test_every_setting_is_declared(declared, data):
    assert set(declared.params) == set(data["tool"]["splent"]["config"])


def test_the_defaults_are_what_the_editor_shows_with_nothing_set(declared):
    shown = appearance_defaults(SimpleNamespace(config={}))
    for key in ("SITE_BRAND_MODE", "SITE_LOGO_SIZE", "SITE_BREADCRUMBS"):
        assert str(declared.params[key].default) == shown[key.lower()], key


def test_the_defaults_say_nothing_the_shell_would_not(declared):
    """An empty name, tagline and logo, and no tokens, read as a missing
    key everywhere they are read (config.get(...) or the fallback)."""
    for key in ("SITE_NAME", "SITE_TAGLINE", "SITE_LOGO", "THEME_TOKENS"):
        assert not declared.params[key].default, key


def test_the_editor_binds_what_it_edits_at_runtime(declared):
    runtime = {k for k, p in declared.params.items() if p.bind == "runtime"}
    assert runtime == set(declared.params) - {"THEME_TOKENS"}


@pytest.mark.parametrize(
    "key, value",
    [
        ("SITE_BRAND_MODE", "icon"),
        ("SITE_BREADCRUMBS", "always"),
        ("SITE_LOGO_SIZE", 8),
        ("SITE_LOGO_SIZE", "big"),
    ],
)
def test_a_value_the_editor_does_not_offer_is_refused(declared, key, value):
    with pytest.raises(schema.ParamError):
        declared.params[key].convert(value)


def test_the_tokens_are_a_table_of_css_values(declared):
    param = declared.params["THEME_TOKENS"]
    assert param.convert('{"primary": "#287FB9"}') == {"primary": "#287FB9"}
    with pytest.raises(schema.ParamError):
        param.convert('{"radius": 14}')
