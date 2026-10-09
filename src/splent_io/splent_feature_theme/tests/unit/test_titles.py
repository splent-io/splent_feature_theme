"""Unit tests for the one title format of the public shell.

A page names itself in its title block and the shell adds the site name,
so every public page reads "Page · Site" in the browser tab, in history and
in a link preview. Pages written before that still carry a suffix of their
own, with an em dash, a middle dot or a bar, and with the site name or the
product's folder name; the shell recognises those and never names the site
twice.
"""

from markupsafe import Markup

from splent_io.splent_feature_theme.titles import (
    SEPARATOR,
    document_title,
    page_name,
)

SITE = "SPLENT Marketplace"


def test_the_separator_is_a_middle_dot():
    assert SEPARATOR == " · "


def test_a_page_name_gets_the_site_name_after_it():
    assert document_title("Product lines", SITE) == "Product lines · SPLENT Marketplace"


def test_a_page_with_no_name_is_titled_by_the_site_alone():
    assert document_title("", SITE) == SITE
    assert document_title("   ", SITE) == SITE
    assert document_title(None, SITE) == SITE


def test_the_default_block_which_is_the_site_name_is_not_doubled():
    assert document_title(SITE, SITE) == SITE


def test_a_hand_written_suffix_is_not_repeated():
    for legacy in (
        "Log in · SPLENT Marketplace",
        "Log in — SPLENT Marketplace",
        "Log in | SPLENT Marketplace",
        "Log in - SPLENT Marketplace",
        "Log in – SPLENT Marketplace",
    ):
        assert document_title(legacy, SITE) == "Log in · SPLENT Marketplace", legacy


def test_the_suffix_is_recognised_whatever_its_case():
    assert document_title("Log in · splent marketplace", SITE) == (
        "Log in · SPLENT Marketplace"
    )


def test_the_product_folder_name_counts_as_the_site_name():
    """Older pages suffix {{ SPLENT_APP }}, the product's folder name."""
    title = document_title(
        "Projects — diversolab_app", "DiversoLab", ["diversolab_app"]
    )

    assert title == "Projects · DiversoLab"


def test_a_title_that_opens_with_the_site_name_is_kept_whole():
    """The home names the site first and adds its tagline."""
    home = "SPLENT Marketplace — Reusable features"

    assert document_title(home, SITE) == home


def test_a_longer_page_name_keeps_its_own_parts():
    assert document_title("Tema 1 · EGC", "EGC Wiki") == "Tema 1 · EGC · EGC Wiki"


def test_a_name_that_merely_ends_like_the_site_is_left_alone():
    """Only a whole segment after a separator is a suffix."""
    assert document_title("The Marketplace", "Marketplace") == (
        "The Marketplace · Marketplace"
    )


def test_no_site_name_leaves_the_title_as_the_page_wrote_it():
    assert document_title("Tema 1", "") == "Tema 1"


def test_rendered_markup_comes_back_as_plain_text():
    """The shell captures the block as escaped markup. The result is plain
    text again, so Jinja escapes it exactly once when it prints it."""
    title = document_title(Markup("R&amp;D"), SITE)

    assert title == "R&D · SPLENT Marketplace"
    assert not isinstance(title, Markup)


def test_page_name_strips_every_suffix_and_nothing_else():
    assert page_name("Log in · SPLENT Marketplace", [SITE]) == "Log in"
    assert page_name("Log in · App · SPLENT Marketplace", [SITE, "App"]) == "Log in"
    assert page_name("Rust — the good parts", [SITE]) == "Rust — the good parts"
    assert page_name(SITE, [SITE]) == ""


def test_page_name_can_also_drop_a_leading_name():
    assert page_name("Configurator · cms_spl", ["Configurator"], leading=True) == (
        "cms_spl"
    )
    assert page_name("Configurator · cms_spl", ["Configurator"]) == (
        "Configurator · cms_spl"
    )


def test_a_dangling_separator_is_not_part_of_the_title():
    """The home writes '{{ site.name }} — {{ site.tagline }}'; with no tagline
    that is 'My App —', which must not become 'My App — · My App'."""
    assert document_title("My App —", "My App") == "My App"
    assert document_title("My App · ", "My App") == "My App"
    assert document_title("| Log in", "My App") == "Log in · My App"
    assert page_name("Log in · My App ·", ["My App"]) == "Log in"
    assert page_name("My App —", ["My App"]) == ""


def test_a_dash_inside_a_word_is_not_a_separator():
    assert document_title("C--", "My App") == "C-- · My App"
