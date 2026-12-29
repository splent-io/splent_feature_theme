"""Derive the breadcrumb trail the shell draws when a page passes none.

Explicit trails came first and still win. A page that hands the shell a
`breadcrumb` list gets exactly that list (see the module docstring of
hooks.py). This module covers every other page, so a product gets a trail
everywhere without any feature wiring anything. It is derived from the URL,
from the COMPOSED nav and from the page name the page already declared in
its title block.

Every level of the address is named the way the reader already knows it.
An address some nav entry or nav child points at takes that entry's label
and link, so /marketplace/spls reads "Product lines" and a rename in the
admin Menus editor renames the crumb too. An address the nav does not know
is a level with no page of its own and is drawn as text, a slug turned into
words ("study-guides" reads "Study Guides") and an identifier left as
written ("cms_spl"). Numeric levels of a dated permalink draw nothing.

The last crumb is the page's name and nothing more. The site name a title
ends with, and any part of the title that only repeats a crumb already in
the trail ("auth · Marketplace" under a Marketplace crumb), are dropped.
A text-only level named exactly like the page is not drawn twice, but a
linked ancestor always stays, since it is the reader's way back. A page
that is called like the section it lives in (/marketplace/marketplace,
/team/team) keeps its own name as the last crumb.

The `site_breadcrumbs` appearance setting governs visibility. "deep" (the
default) draws the trail only on pages two levels down or more, where a
reader can actually be lost; "all" draws it on every page except the home;
"off" never draws it.
"""

import re
from urllib.parse import unquote

from flask_babel import gettext as _

from splent_io.splent_feature_theme.titles import page_name, plain

# A slug is lowercase words joined by dashes; it reads better as words. Any
# other segment (cms_spl, SE101, v2.1) is a name and is shown as written.
_SLUG = re.compile(r"^[a-z]+(?:[- ][a-z]+)*$")


def build_trail(path, page_title, nav, mode="deep", site_names=()):
    """The automatic trail for `path`, or None when nothing should render.

    `nav` is compose_nav() output ({label, href} dicts, optionally with
    `children` of the same shape), `page_title` the page's title block and
    `site_names` the spellings of the site a title may end with. Any unknown
    mode behaves like "deep", the default.
    """
    mode = (mode or "").strip().lower()
    if mode == "off":
        return None
    segments = [unquote(s) for s in (path or "").split("/") if s]
    if not segments:
        return None  # the home is the trail's root, never a page on it
    if mode != "all" and len(segments) < 2:
        return None

    known = _nav_addresses(nav)
    home = {"label": _("Home"), "url": "/"}
    trail = [home]
    for depth, segment in enumerate(segments[:-1], start=1):
        entry = known.get(_address("/".join(segments[:depth])))
        if entry is not None:
            trail.append({"label": entry["label"], "url": entry["href"]})
        elif segment.isdigit():
            # Date-shaped permalinks (/2026/06/20/slug/) would read as
            # Home > 2026 > 06 > 20 > Title; the numbers locate nothing a
            # reader can navigate to, so they draw no crumb.
            continue
        else:
            # A level with no page of its own; the block renders it as text.
            trail.append({"label": _named(segment), "url": None})

    here = _address(path)
    written = page_name(page_title, list(site_names or ()), leading=False)
    title = page_name(written, [c["label"] for c in trail[1:]], leading=True)
    if not title:
        # The title only repeats a crumb. A page that really is called like
        # a section it lives in (the marketplace feature's own sheet at
        # /marketplace/marketplace) keeps its name as written; any other
        # page is named by its own address ("News" at /news/archive reads
        # "Archive").
        if (
            written
            and _same(written, segments[-1])
            and _linked_elsewhere(trail, written, here)
        ):
            title = written
        else:
            own = known.get(here)
            title = own["label"] if own else _named(segments[-1])

    # A level named exactly like the page says the same thing twice, but
    # only a level that leads nowhere else may go. A linked ancestor is the
    # reader's way back and always stays.
    trail = [trail[0]] + [
        c
        for c in trail[1:]
        if not (_same(c["label"], title) and not _elsewhere(c, here))
    ]
    trail.append({"label": title, "url": None})
    return trail


def _address(href):
    """An address in the one spelling the trail compares: a leading slash,
    no trailing one and no query."""
    return "/" + (href or "").split("?", 1)[0].strip("/")


def _same(label, text):
    """Whether a crumb label and a title or segment say the same thing,
    regardless of case, of markup and of a slug's dashes."""
    a = plain(label).strip().lower()
    b = plain(text).strip().lower()
    return a == b or a == _humanise(b).lower()


def _elsewhere(crumb, here):
    """Whether a crumb links to an address other than the current one."""
    return bool(crumb.get("url")) and _address(crumb["url"]) != here


def _linked_elsewhere(trail, label, here):
    return any(_same(c["label"], label) and _elsewhere(c, here) for c in trail[1:])


def _nav_addresses(nav):
    """Every address the nav points at, mapped to its entry. Top-level
    entries win over children that point at the same place."""
    known = {}
    for item in nav or ():
        for entry in [item, *(item.get("children") or ())]:
            href = (entry.get("href") or "").strip()
            if not href.startswith("/") or not entry.get("label"):
                continue  # an external link names no level of this site
            known.setdefault(_address(href), entry)
    return known


def _named(segment):
    """A level nobody named, as text, in the reader's language when a feature
    translates that word (/survey/2026 reads "Encuesta" in Spanish)."""
    return _(_humanise(segment))


def _humanise(segment):
    """A URL segment as readable text: a slug turned into capitalised words,
    any other name left exactly as written."""
    text = segment.strip()
    if _SLUG.match(text):
        return text.replace("-", " ").title()
    return text
