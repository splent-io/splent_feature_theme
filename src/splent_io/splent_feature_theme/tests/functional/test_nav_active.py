"""Only the most specific nav entry is marked as the current section.

With a "Marketplace" entry at /marketplace and a "Product lines" entry at
/marketplace/spls, a page under /marketplace/spls lit both, because every
entry whose address was a prefix of the path counted. Now only the entry
with the longest matching address is active.
"""

import re

import pytest
from flask import render_template

from splent_framework.nav import nav_registry


@pytest.fixture
def nested_nav_items():
    nav_registry.register_nav_item("catalogue", "Catalogue", "/catalogue", order=10)
    nav_registry.register_nav_item("lines", "Lines", "/catalogue/lines", order=20)
    yield
    nav_registry._nav_items.pop("catalogue", None)
    nav_registry._nav_items.pop("lines", None)


def _active_labels(html):
    return re.findall(
        r'<a href="[^"]*" class="is-active" aria-current="page">([^<]+)</a>', html
    )


def test_only_the_longest_matching_entry_is_active(test_app, nested_nav_items):
    with test_app.test_request_context("/catalogue/lines/cms"):
        html = render_template("public_base.html")
    assert _active_labels(html) == ["Lines"]


def test_the_parent_entry_is_active_on_its_own_pages(test_app, nested_nav_items):
    with test_app.test_request_context("/catalogue/auth"):
        html = render_template("public_base.html")
    assert _active_labels(html) == ["Catalogue"]


def test_an_exact_match_wins(test_app, nested_nav_items):
    with test_app.test_request_context("/catalogue"):
        html = render_template("public_base.html")
    assert _active_labels(html) == ["Catalogue"]


@pytest.fixture
def twin_nav_items():
    # Keys of their own, so a product's real events entry is neither
    # replaced by these nor dropped from the registry when they go.
    nav_registry.register_nav_item("twin_events", "Events", "/events", order=10)
    nav_registry.register_nav_item("twin_agenda", "Agenda", "/events/", order=20)
    yield
    nav_registry._nav_items.pop("twin_events", None)
    nav_registry._nav_items.pop("twin_agenda", None)


@pytest.mark.usefixtures("in_english")
def test_two_entries_with_the_same_address_light_only_the_first(
    test_app, twin_nav_items
):
    """One page, one aria-current: screen readers announce a single one."""
    with test_app.test_request_context("/events/2026"):
        html = render_template("public_base.html")
    assert _active_labels(html) == ["Events"]
