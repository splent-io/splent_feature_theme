import pytest

from splent_framework.fixtures.fixtures import *  # noqa: F401,F403


@pytest.fixture
def in_english(test_app, test_client, monkeypatch):
    """The test client reads the site in English, the language these tests assert.

    A product speaks its own language (a Spanish wiki answers in Spanish), so a
    test that reads English text asks for it, the way the language switcher
    does, and English is offered for the length of the test if the product
    does not offer it.
    """
    supported = list(test_app.config.get("BABEL_SUPPORTED_LOCALES") or ["en"])
    if "en" not in supported:
        monkeypatch.setitem(
            test_app.config, "BABEL_SUPPORTED_LOCALES", [*supported, "en"]
        )
    # A template rendered under test_request_context has no session to read,
    # so the product's default language is English too while the test runs.
    monkeypatch.setitem(test_app.config, "BABEL_DEFAULT_LOCALE", "en")
    with test_client.session_transaction() as session:
        session["locale"] = "en"
    return test_client
