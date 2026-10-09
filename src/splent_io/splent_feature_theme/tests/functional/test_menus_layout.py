"""The Menus editor on a phone.

At 390px every row squeezed its label to a few letters ("Marke",
"Config") and pushed the up, down and Hide buttons past the card's edge.
The rows now wrap instead of squeezing: the buttons keep together in one
group, the fields take the width they need, and no inline width pins a
field.
"""

import pytest

auth_models = pytest.importorskip("splent_io.splent_feature_auth.models")
from splent_framework.db import db  # noqa: E402


@pytest.fixture
def menus_html(test_client, test_app):
    with test_app.app_context():
        db.session.add(
            auth_models.User(
                email="menus-admin@example.com",
                password="secret12",
                role="admin",
                active=True,
            )
        )
        db.session.commit()
    test_client.post(
        "/login", data={"email": "menus-admin@example.com", "password": "secret12"}
    )
    response = test_client.get("/admin/menus")
    assert response.status_code == 200
    return response.get_data(as_text=True)


def test_no_field_is_pinned_to_a_fixed_width(menus_html):
    assert "max-width:240px" not in menus_html


def test_rows_wrap_instead_of_squeezing(menus_html):
    assert ".menu-row { display: flex; flex-wrap: wrap;" in menus_html
    assert "@media (max-width: 575.98px)" in menus_html


def test_every_row_keeps_its_buttons_in_one_group(menus_html):
    rows = menus_html.count('class="card-body menu-row')
    groups = menus_html.count('class="menu-row__actions"')
    # The two <template> rows count on both sides.
    assert rows >= 2
    assert groups == rows
