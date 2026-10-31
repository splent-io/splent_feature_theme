"""Who sees the Appearance and Menus entries in the panel sidebar.

The screens are for administrators (``splent_framework.roles.ADMIN_ROLES``) and the links
were drawn for every signed-in account. In the marketplace rehearsal a plain
user and a staff member both saw them and got a 403 on click. The link and
the gate now ask the same question.
"""

from types import SimpleNamespace

import pytest
from flask import Blueprint, Flask
from flask_babel import Babel

from splent_io.splent_feature_theme import hooks


def _account(role, active=True, authenticated=True):
    return SimpleNamespace(role=role, active=active, is_authenticated=authenticated)


@pytest.fixture
def app():
    app = Flask(__name__)
    Babel(app)
    bp = Blueprint("theme", __name__)
    bp.add_url_rule("/admin/appearance", "admin_appearance", lambda: "")
    bp.add_url_rule("/admin/menus", "admin_menus", lambda: "")
    app.register_blueprint(bp)
    return app


LINKS = [
    (hooks.appearance_admin_link, "/admin/appearance"),
    (hooks.menus_admin_link, "/admin/menus"),
]


@pytest.mark.parametrize("link, href", LINKS)
def test_an_administrator_sees_the_link(app, monkeypatch, link, href):
    monkeypatch.setattr(hooks, "current_user", _account("admin"))
    with app.test_request_context("/admin"):
        assert f'href="{href}"' in link()


@pytest.mark.parametrize("link, href", LINKS)
@pytest.mark.parametrize(
    "account",
    [
        _account("user"),
        _account("staff"),
        _account(None),
        _account("admin", active=False),
        _account("admin", authenticated=False),
        SimpleNamespace(is_authenticated=False),
    ],
)
def test_an_account_the_screen_refuses_does_not_see_it(
    app, monkeypatch, link, href, account
):
    monkeypatch.setattr(hooks, "current_user", account)
    with app.test_request_context("/account"):
        assert link() == ""


def test_the_link_follows_the_roles_the_route_allows(app, monkeypatch):
    monkeypatch.setattr(hooks, "ADMIN_ROLES", ("admin", "editor"))
    monkeypatch.setattr(hooks, "current_user", _account("editor"))
    with app.test_request_context("/admin"):
        assert 'href="/admin/menus"' in hooks.menus_admin_link()
