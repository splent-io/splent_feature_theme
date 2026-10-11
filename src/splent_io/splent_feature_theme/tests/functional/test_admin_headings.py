"""The editors' headings follow the admin panel's own hierarchy.

The dashboard, Users and My account open with a large bold page heading.
Appearance and Menus used a small one with bigger section headings below
it, so the page read upside down. They now open with the dashboard's page
heading, and every section heading is a size below it.
"""

import re

import pytest

auth_models = pytest.importorskip("splent_io.splent_feature_auth.models")
from splent_framework.db import db  # noqa: E402


def _admin(test_client, test_app):
    with test_app.app_context():
        db.session.add(
            auth_models.User(
                email="headings@example.com",
                password="secret12",
                role="admin",
                active=True,
            )
        )
        db.session.commit()
    test_client.post(
        "/login", data={"email": "headings@example.com", "password": "secret12"}
    )
    return test_client


@pytest.mark.usefixtures("in_english")
@pytest.mark.parametrize(
    "path, heading", [("/admin/appearance", "Appearance"), ("/admin/menus", "Menus")]
)
def test_the_page_heading_is_the_dashboards(test_client, test_app, path, heading):
    html = _admin(test_client, test_app).get(path).get_data(as_text=True)

    assert f'<h1 class="h2 mb-0"><b>{heading}</b></h1>' in html
    assert html.count("<h1") == 1


@pytest.mark.parametrize("path", ["/admin/appearance", "/admin/menus"])
def test_every_section_heading_is_a_size_below(test_client, test_app, path):
    html = _admin(test_client, test_app).get(path).get_data(as_text=True)
    sections = re.findall(r'<h2 class="([^"]*)"', html)

    assert sections
    for classes in sections:
        assert "h3" in classes.split(), classes
