"""The 404 page a product serves.

Every product used to answer a missing address with the bare page its
scaffold shipped, in English, with a stylesheet and an icon from a static
folder the public site never uses, and the copy the Appearance panel offers
to edit was never shown. The theme now registers the handler itself, so
these go through the test client: the contract is what an anonymous reader
gets back, not what a template renders.
"""

import pytest

from splent_framework.services.service_locator import service_proxy


@pytest.fixture
def locales(test_app):
    """Spanish by default and English on offer for one test, whatever the
    product's environment says, restored afterwards."""
    keys = ("BABEL_DEFAULT_LOCALE", "BABEL_SUPPORTED_LOCALES")
    old = {key: test_app.config.get(key) for key in keys}
    test_app.config["BABEL_DEFAULT_LOCALE"] = "es"
    test_app.config["BABEL_SUPPORTED_LOCALES"] = ["es", "en"]
    yield
    for key, value in old.items():
        test_app.config[key] = value


def _set(app, values):
    with app.app_context():
        service_proxy("SettingsService").set_many(values)


def test_a_missing_page_wears_the_public_shell(test_client):
    response = test_client.get("/no-such-page")
    html = response.get_data(as_text=True)

    assert response.status_code == 404
    assert 'class="cms-public"' in html
    assert 'class="site-header"' in html
    assert "/theme/css/public.css" in html
    assert '<a class="btn btn-primary" href="/">' in html


def test_a_missing_page_speaks_the_language_in_force(test_client, locales):
    html = test_client.get("/no-such-page").get_data(as_text=True)

    assert '<html lang="es">' in html
    assert "Página no encontrada" in html
    assert "Page Not Found" not in html


def test_the_switcher_changes_the_language_of_the_missing_page(test_client, locales):
    test_client.get("/lang/en")
    html = test_client.get("/no-such-page").get_data(as_text=True)

    assert '<html lang="en">' in html
    assert "Page not found" in html


def test_a_missing_page_says_what_the_appearance_panel_says(test_client, test_app):
    _set(
        test_app,
        {
            "site_404_title": "Esa página no está",
            "site_404_text": "Prueba desde el menú de cursos.",
            "site_404_cta": "Ir a los cursos",
        },
    )
    html = test_client.get("/no-such-page").get_data(as_text=True)

    assert "<title>Esa página no está" in html
    assert '<h1 class="error-page__title">Esa página no está</h1>' in html
    assert "Prueba desde el menú de cursos." in html
    assert ">Ir a los cursos</a>" in html


def test_empty_appearance_fields_keep_the_translated_copy(
    test_client, test_app, locales
):
    """Saving the Appearance form once stores every field, empty ones too."""
    _set(test_app, {"site_404_title": "", "site_404_text": "", "site_404_cta": ""})
    html = test_client.get("/no-such-page").get_data(as_text=True)

    assert '<h1 class="error-page__title">Página no encontrada</h1>' in html


def test_a_missing_page_is_not_one_for_crawlers(test_client):
    html = test_client.get("/deep/missing/address").get_data(as_text=True)

    assert '<meta name="robots" content="noindex, nofollow">' in html
    assert 'rel="canonical"' not in html
    # No trail derived from an address that leads nowhere.
    assert "breadcrumb-trail" not in html


def test_a_missing_page_links_only_assets_the_product_ships(test_client, test_app):
    import os

    html = test_client.get("/no-such-page").get_data(as_text=True)
    folder = test_app.static_folder or ""
    for line in html.splitlines():
        if 'rel="icon"' in line or 'rel="shortcut icon"' in line:
            href = line.split('href="', 1)[1].split('"', 1)[0]
            # The framework may version static URLs (?v=...) so a new
            # release is fetched again; the file is the path before it.
            name = href.split("/static/", 1)[1].split("?", 1)[0]
            assert os.path.exists(os.path.join(folder, name)), name


def test_a_missing_page_never_becomes_a_server_error(test_client, monkeypatch):
    """Whatever stops the themed page from rendering, the answer stays 404."""

    def broken(*args, **kwargs):
        raise RuntimeError("no template today")

    monkeypatch.setattr("splent_io.splent_feature_theme.errors.render_template", broken)
    response = test_client.get("/no-such-page")

    assert response.status_code == 404
    assert "cms-public" not in response.get_data(as_text=True)
