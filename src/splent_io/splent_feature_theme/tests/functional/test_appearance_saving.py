"""What pressing Save in the Appearance editor writes.

One Save with nothing touched used to store every pre-filled value as a
panel override (nine rows in the marketplace rehearsal), so a later skin
release could change its colours and the site would never show it. Only
what the admin changed is stored now. These post the form the way a
browser would, from the page itself.
"""

from html.parser import HTMLParser

import pytest

auth_models = pytest.importorskip("splent_io.splent_feature_auth.models")
from splent_framework.db import db  # noqa: E402
from splent_framework.services.service_locator import service_proxy  # noqa: E402
from splent_io.splent_feature_theme.appearance import APPEARANCE_FIELDS  # noqa: E402


class _Form(HTMLParser):
    """The values a browser would submit for the form as rendered."""

    def __init__(self):
        super().__init__()
        self.values = {}
        self._select = None

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "input" and attrs.get("name"):
            value = attrs.get("value") or ""
            if attrs.get("type") == "color":
                # What a colour input posts: lowercase six-digit hex.
                value = value.lower()
            self.values[attrs["name"]] = value
        elif tag == "select":
            self._select = attrs.get("name")
        elif tag == "option" and self._select:
            if "selected" in attrs or self._select not in self.values:
                self.values[self._select] = attrs.get("value", "")

    def handle_endtag(self, tag):
        if tag == "select":
            self._select = None


def _admin(test_client, test_app):
    with test_app.app_context():
        user = auth_models.User(
            email="admin@example.com", password="secret12", role="admin", active=True
        )
        db.session.add(user)
        db.session.commit()
    test_client.post(
        "/login", data={"email": "admin@example.com", "password": "secret12"}
    )
    return test_client


def _as_shown(client):
    form = _Form()
    form.feed(client.get("/admin/appearance").get_data(as_text=True))
    form.values.pop("csrf_token", None)
    return form.values


def _stored(test_app):
    with test_app.app_context():
        stored = service_proxy("SettingsService").all_dict()
    return {key: value for key, value in stored.items() if key in APPEARANCE_FIELDS}


def test_saving_an_untouched_form_stores_nothing(test_client, test_app):
    client = _admin(test_client, test_app)
    posted = _as_shown(client)
    assert set(APPEARANCE_FIELDS) <= set(posted)

    response = client.post("/admin/appearance", data=posted)

    assert response.status_code == 302
    assert _stored(test_app) == {}


def test_only_what_the_admin_changed_is_stored(test_client, test_app):
    client = _admin(test_client, test_app)
    posted = _as_shown(client)
    posted["site_tagline"] = "Features for every product"
    posted["brand_accent"] = "#ff0000"

    client.post("/admin/appearance", data=posted)

    assert _stored(test_app) == {
        "site_tagline": "Features for every product",
        "brand_accent": "#ff0000",
    }


def test_a_saved_override_survives_the_next_untouched_save(test_client, test_app):
    client = _admin(test_client, test_app)
    posted = _as_shown(client)
    posted["brand_accent"] = "#ff0000"
    client.post("/admin/appearance", data=posted)

    client.post("/admin/appearance", data=_as_shown(client))

    assert _stored(test_app) == {"brand_accent": "#ff0000"}


def test_setting_a_colour_back_clears_the_override(test_client, test_app):
    client = _admin(test_client, test_app)
    original = _as_shown(client)
    changed = dict(original, brand_accent="#ff0000")
    client.post("/admin/appearance", data=changed)

    client.post("/admin/appearance", data=original)

    assert not _stored(test_app).get("brand_accent")
