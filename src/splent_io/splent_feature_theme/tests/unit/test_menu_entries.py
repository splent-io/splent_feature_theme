"""The Appearance and Menus entries in the application shell's menu registry.

The theme registers them in the Administration section without naming any
roles, so each one takes the roles role_required gives its screen and the
menu offers the editors to exactly the accounts the editors let in.
"""

from types import SimpleNamespace

import pytest
from flask import Flask
from flask_login import LoginManager, login_user

import splent_io.splent_feature_theme.routes  # noqa: F401  (the gated screens)
from splent_framework.nav.menu_registry import clear_menus, get_menu_items, menu
from splent_io.splent_feature_theme import init_feature, theme_bp

KEYS = ["theme_appearance", "theme_menus"]


class _Account(SimpleNamespace):
    is_authenticated = True
    is_anonymous = False

    @property
    def is_active(self):
        return self.active

    def get_id(self):
        return str(self.id)


@pytest.fixture
def app(no_access_policies):
    clear_menus()
    app = Flask(__name__)
    app.config.update(SECRET_KEY="test", TESTING=True)
    LoginManager(app).user_loader(lambda account_id: None)
    app.register_blueprint(theme_bp)
    init_feature(app)
    yield app
    clear_menus()


def _admin_entries(app, account=None):
    with app.test_request_context("/admin/appearance"):
        if account is not None:
            login_user(account, force=True)
        return [entry["key"] for entry in menu("admin")]


def test_both_editors_are_in_the_administration_section(app):
    items = {item.key: item for item in get_menu_items() if item.key in KEYS}

    assert [items[key].section for key in KEYS] == ["admin", "admin"]
    assert [items[key].order for key in KEYS] == [40, 50]
    assert [items[key].icon for key in KEYS] == ["sliders", "menu"]
    assert items["theme_appearance"].endpoint == "theme.admin_appearance"
    assert items["theme_menus"].endpoint == "theme.admin_menus"


def test_the_entries_name_no_roles_of_their_own(app):
    assert all(item.roles is None for item in get_menu_items() if item.key in KEYS)


def test_an_administrator_sees_both(app):
    assert _admin_entries(app, _Account(id=1, role="admin", active=True)) == KEYS


@pytest.mark.parametrize(
    "account",
    [
        _Account(id=2, role="user", active=True),
        _Account(id=3, role="staff", active=True),
        _Account(id=4, role="admin", active=False),
        None,
    ],
    ids=["user", "staff", "inactive admin", "anonymous"],
)
def test_an_account_the_editors_refuse_sees_neither(app, account):
    assert _admin_entries(app, account) == []


def test_the_current_page_is_marked(app):
    with app.test_request_context("/admin/menus"):
        login_user(_Account(id=1, role="admin", active=True), force=True)
        current = [entry["key"] for entry in menu("admin") if entry["active"]]

    assert current == ["theme_menus"]
