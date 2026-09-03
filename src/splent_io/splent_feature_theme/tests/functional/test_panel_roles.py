"""Who may edit the appearance and the menus.

They are the public face of the site, and every signed-in account used to be
able to change them, plain readers included. Administrators only.
"""

import pytest

auth_models = pytest.importorskip("splent_io.splent_feature_auth.models")
from splent_framework.db import db  # noqa: E402


def _sign_in(test_client, test_app, email, role):
    with test_app.app_context():
        user = auth_models.User(
            email=email, password="secret12", role=role, active=True
        )
        db.session.add(user)
        db.session.commit()
    test_client.post("/login", data={"email": email, "password": "secret12"})
    return test_client


@pytest.mark.parametrize("path", ["/admin/appearance", "/admin/menus"])
def test_a_plain_account_is_refused(test_client, test_app, path):
    client = _sign_in(test_client, test_app, "reader@example.com", "user")
    assert client.get(path).status_code == 403
    assert client.post(path, data={"site_name": "hacked"}).status_code == 403


@pytest.mark.parametrize("path", ["/admin/appearance", "/admin/menus"])
def test_an_administrator_gets_in(test_client, test_app, path):
    client = _sign_in(test_client, test_app, "admin@example.com", "admin")
    assert client.get(path).status_code == 200


def test_anonymous_is_sent_to_login(test_client):
    assert test_client.get("/admin/appearance").status_code in (302, 401)
