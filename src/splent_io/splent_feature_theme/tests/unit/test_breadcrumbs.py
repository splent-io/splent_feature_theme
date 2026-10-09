"""Unit tests for the automatic breadcrumb builder."""

import pytest

from splent_io.splent_feature_theme import breadcrumbs
from splent_io.splent_feature_theme.breadcrumbs import build_trail

NAV = [{"key": "post", "label": "News", "href": "/news"}]

# The marketplace's own nav: a section, two addresses inside it, and a
# second section with a page per product line.
STORE_NAV = [
    {"label": "Marketplace", "href": "/marketplace"},
    {"label": "Product lines", "href": "/marketplace/spls"},
    {"label": "Publish", "href": "/marketplace/publish"},
    {"label": "Configurator", "href": "/configurator"},
]
SITE = ["SPLENT Marketplace", "splent_marketplace_app"]


@pytest.fixture(autouse=True)
def _no_translation(monkeypatch):
    monkeypatch.setattr(breadcrumbs, "_", lambda s: s)


def _labels(trail):
    return [c["label"] for c in trail]


def test_numeric_segments_draw_no_crumb():
    """Date-shaped permalinks skip the numbers: Home > Title, not 2026 > 06."""
    trail = build_trail("/2026/06/20/diverso-days-2026/", "Diverso Days 2026", NAV)
    assert _labels(trail) == ["Home", "Diverso Days 2026"]


def test_section_crumb_comes_from_the_nav():
    trail = build_trail("/news/category/research", "Research", NAV)
    assert _labels(trail) == ["Home", "News", "Category", "Research"]
    assert trail[1]["url"] == "/news"


# ── The last crumb is the page's name, nothing more ─────────────────────


def test_the_site_suffix_never_reaches_the_last_crumb():
    trail = build_trail(
        "/marketplace/spls",
        "Product lines · SPLENT Marketplace",
        STORE_NAV,
        site_names=SITE,
    )
    assert _labels(trail) == ["Home", "Marketplace", "Product lines"]


def test_a_suffix_that_repeats_a_crumb_is_dropped():
    """'auth · Marketplace': the section is already the crumb before it."""
    trail = build_trail("/marketplace/auth", "auth · Marketplace", STORE_NAV)
    assert _labels(trail) == ["Home", "Marketplace", "auth"]


def test_a_prefix_that_repeats_a_crumb_is_dropped():
    """'Configurator · sample_splent_spl' read Configurator twice."""
    trail = build_trail(
        "/configurator/sample_splent_spl", "Configurator · sample_splent_spl", STORE_NAV
    )
    assert _labels(trail) == ["Home", "Configurator", "sample_splent_spl"]


def test_an_em_dash_inside_a_page_name_is_kept():
    trail = build_trail("/news/rust", "Rust — the good parts", NAV)
    assert trail[-1]["label"] == "Rust — the good parts"


def test_the_legacy_em_dash_suffix_is_still_stripped():
    trail = build_trail(
        "/library/tema-1", "Tema 1 — EGC Wiki", [], site_names=["EGC Wiki"]
    )
    assert trail[-1]["label"] == "Tema 1"


# ── Every level the nav knows is named the way the nav names it ─────────


def test_an_inner_address_the_nav_knows_takes_the_nav_label_and_link():
    trail = build_trail("/marketplace/spls/cms_spl", "cms_spl", STORE_NAV)

    assert _labels(trail) == ["Home", "Marketplace", "Product lines", "cms_spl"]
    assert trail[2]["url"] == "/marketplace/spls"


def test_a_nav_child_names_its_address_too():
    nav = [
        {
            "label": "Research",
            "href": "/research",
            "children": [{"label": "Projects", "href": "/research/projects"}],
        }
    ]
    trail = build_trail("/research/projects/splent", "SPLENT", nav)

    assert _labels(trail) == ["Home", "Research", "Projects", "SPLENT"]
    assert trail[2]["url"] == "/research/projects"


def test_a_trailing_slash_on_either_side_still_matches():
    nav = [{"label": "Product lines", "href": "/marketplace/spls/"}]
    trail = build_trail("/marketplace/spls/cms_spl/", "cms_spl", nav)

    assert _labels(trail) == ["Home", "Marketplace", "Product lines", "cms_spl"]


def test_a_page_without_a_title_is_named_by_the_nav():
    trail = build_trail("/marketplace/spls", "", STORE_NAV)
    assert trail[-1]["label"] == "Product lines"


def test_a_page_titled_only_with_the_site_name_falls_back_to_its_address():
    trail = build_trail(
        "/marketplace/spls", "SPLENT Marketplace", STORE_NAV, site_names=SITE
    )
    assert trail[-1]["label"] == "Product lines"


# ── Segments the nav does not know ──────────────────────────────────────


def test_an_unknown_slug_reads_as_words():
    trail = build_trail("/library/study-guides/tema-1", "Tema 1", [])
    assert trail[2] == {"label": "Study Guides", "url": None}


def test_an_identifier_segment_is_shown_as_written():
    """'cms_spl' is a name, not a slug; 'Cms_Spl' would misspell it."""
    trail = build_trail("/lines/cms_spl/releases", "Releases", [])
    assert trail[2]["label"] == "cms_spl"


def test_an_encoded_segment_is_decoded():
    trail = build_trail("/tags/machine%20learning/page", "Page", [])
    assert trail[2]["label"] == "Machine Learning"


# ── No crumb says the same thing twice ──────────────────────────────────


def test_a_title_that_only_repeats_a_crumb_names_the_page_by_its_address():
    nav = [{"label": "News", "href": "/news"}]
    trail = build_trail("/news/archive", "News", nav)

    assert _labels(trail) == ["Home", "News", "Archive"]


def test_a_level_named_like_the_page_is_not_drawn_twice():
    trail = build_trail("/docs/install/install", "", [])

    assert _labels(trail) == ["Home", "Docs", "Install"]


def test_a_page_named_like_a_linked_ancestor_keeps_the_ancestor_and_its_name():
    """The marketplace feature's own sheet, /marketplace/marketplace, read
    'Home > Marketplace' with no link back: it claimed to be the list."""
    trail = build_trail("/marketplace/marketplace", "marketplace", STORE_NAV)

    assert _labels(trail) == ["Home", "Marketplace", "marketplace"]
    assert trail[1]["url"] == "/marketplace"
    assert trail[2]["url"] is None


def test_a_self_named_page_keeps_its_title_as_written_behind_a_site_suffix():
    nav = [{"label": "Team", "href": "/team"}]
    trail = build_trail(
        "/team/team", "Team — InnoSoft Days", nav, site_names=["InnoSoft Days"]
    )

    assert _labels(trail) == ["Home", "Team", "Team"]
    assert trail[1]["url"] == "/team"


def test_a_linked_ancestor_is_never_dropped_as_a_duplicate():
    nav = [{"label": "Blog", "href": "/blog"}]
    trail = build_trail("/blog/blog", "", nav)

    assert trail[1] == {"label": "Blog", "url": "/blog"}
    assert len(trail) == 3


def test_the_home_is_never_a_page_on_its_own_trail():
    assert build_trail("/", "Home", NAV, mode="all") is None


def test_modes_still_decide_where_the_trail_is_drawn():
    assert build_trail("/news", "News", NAV) is None
    assert _labels(build_trail("/news", "News", NAV, mode="all")) == ["Home", "News"]
    assert build_trail("/news/a/b", "B", NAV, mode="off") is None
