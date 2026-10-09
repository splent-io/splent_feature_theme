"""What the base stylesheet promises the article body.

A long URL or a word with no space in it used to widen the page on a phone
and scroll the whole document sideways. There is no browser here, so this
reads the stylesheet the shell serves and checks the rules are in it.
"""

import re

import pytest


def _rules(css):
    """(selectors, declarations) for every rule, comments stripped."""
    css = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
    out = []
    for selectors, body in re.findall(r"([^{}]+)\{([^{}]*)\}", css):
        names = [s.strip() for s in selectors.split(",") if s.strip()]
        decls = {}
        for decl in body.split(";"):
            if ":" in decl:
                prop, value = decl.split(":", 1)
                decls[prop.strip()] = value.strip()
        out.append((names, decls))
    return out


@pytest.fixture(scope="module")
def prose_rules(test_app):
    with test_app.test_client() as client:
        response = client.get("/theme/css/public.css")
    assert response.status_code == 200
    rules = _rules(response.get_data(as_text=True))

    def declarations(selector):
        found = {}
        for names, decls in rules:
            if selector in names:
                found.update(decls)
        return found

    return declarations


def test_words_may_break_anywhere_in_the_body(prose_rules):
    assert prose_rules(".prose")["overflow-wrap"] == "anywhere"
    assert prose_rules(".prose code")["word-break"] == "break-word"


def test_code_blocks_scroll_instead_of_wrapping(prose_rules):
    pre = prose_rules(".prose pre")
    assert pre["overflow-x"] == "auto"
    assert pre["max-width"] == "100%"
    assert pre["word-break"] == "normal"
    assert prose_rules(".prose pre code")["word-break"] == "normal"


def test_images_never_exceed_the_column(prose_rules):
    img = prose_rules(".prose img")
    assert img["max-width"] == "100%"
    assert img["height"] == "auto"


def test_tables_scroll_in_their_own_box(prose_rules):
    table = prose_rules(".prose table")
    assert table["display"] == "block"
    assert table["overflow-x"] == "auto"
    assert table["max-width"] == "100%"


# --- the breadcrumb on a phone ---------------------------------------------


def test_home_never_shrinks_to_an_ellipsis(prose_rules):
    """At 390 px the trail read "Ho… > Configurat… > Configure sa…"."""
    assert (
        prose_rules(
            ".breadcrumb-level:has(> .breadcrumb-link > .breadcrumb-home-icon)"
        ).get("flex-shrink")
        == "0"
    )


def test_the_current_page_gives_up_room_well_before_its_ancestors(prose_rules):
    rules = prose_rules(".breadcrumb-level:last-child")

    assert int(rules["flex-shrink"]) >= 10
    assert rules.get("min-width", "0") not in ("0", "")


def test_a_short_current_label_is_never_padded_out(prose_rules):
    """A plain 'min-width: 4.5em' made 'auth' take 4.5em too, and so the
    ancestors shrank sooner than they had to. The minimum is the smaller of
    4.5em and the label itself: the label's own width is the basis, 4.5em is
    its preferred width and the automatic minimum takes the smaller one.
    (min(4.5em, max-content) is not valid CSS and would drop the minimum.)"""
    rules = prose_rules(".breadcrumb-level:last-child")

    assert rules["min-width"] == "auto"
    assert rules["flex-basis"] == "content"
    assert rules["width"] == "4.5em"
    assert "max-content" not in rules["min-width"]
