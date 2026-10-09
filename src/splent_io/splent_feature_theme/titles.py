"""The one title format of the public shell: the page's name, then the site.

A page names only itself in its title block::

    {% block title %}{{ _("Product lines") }}{% endblock %}

and the shell writes ``Product lines · SPLENT Marketplace`` into <title> and
og:title. The site name is whatever the Appearance panel says it is today,
so a rename reaches every tab and every link preview, and no feature has to
know which separator the product uses.

Pages written before the shell did this still add a suffix by hand, with an
em dash, a middle dot or a bar, and with the site name or the product's
folder name (``{{ SPLENT_APP }}``). Those suffixes are recognised as whole
segments after a separator and dropped before the shell adds its own, so an
old page and a new one read the same and no title names the site twice.

The breadcrumb uses the same code to find the page's name for its last crumb
(see breadcrumbs.py).
"""

SEPARATOR = " · "

# Every separator a title in the wild puts between the page and the site.
# A suffix is only ever a whole segment after one of these, so a page called
# "The Marketplace" on a site called "Marketplace" keeps its name.
SEPARATORS = (" · ", " — ", " – ", " | ", " - ")


def plain(text):
    """``text`` as plain str. The shell captures the title block as escaped
    markup; returning that markup's text lets Jinja escape it exactly once."""
    if text is None:
        return ""
    unescape = getattr(text, "unescape", None)
    return str(unescape() if callable(unescape) else text)


def _trim(text):
    """``text`` without a separator that has nothing beyond it.

    The home writes "{{ site.name }} — {{ site.tagline }}", which is
    "Site —" on a site with no tagline. A separator only counts when it
    stands on its own, so a dash inside a word ("C--") is left alone.
    """
    text = text.strip()
    marks = [sep.strip() for sep in SEPARATORS]
    changed = True
    while changed and text:
        changed = False
        for mark in marks:
            if text == mark:
                return ""
            if text.endswith(" " + mark):
                text = text[: -len(mark)].rstrip()
                changed = True
            elif text.startswith(mark + " "):
                text = text[len(mark) :].lstrip()
                changed = True
    return text


def _names(names):
    seen = []
    for name in names or ():
        name = plain(name).strip()
        if name and name.lower() not in seen:
            seen.append(name.lower())
    # Longest first, so "SPLENT Marketplace" goes before "Marketplace".
    return sorted(seen, key=len, reverse=True)


def page_name(title, names, leading=False):
    """``title`` without the segments that only repeat one of ``names``.

    Trailing segments always go; leading ones too when ``leading`` is set
    (the breadcrumb sets it, since a crumb before the last one already says
    them). Only whole segments after a separator match, compared without
    regard to case. A title that is nothing but one of the names comes back
    empty: it names no page.
    """
    text = _trim(plain(title))
    lowered = _names(names)
    changed = True
    while changed and text:
        changed = False
        text = _trim(text)
        low = text.lower()
        for name in lowered:
            for sep in SEPARATORS:
                tail = sep + name
                if len(low) > len(tail) and low.endswith(tail):
                    text = text[: -len(tail)].rstrip()
                    changed = True
                    break
                head = name + sep
                if leading and len(low) > len(head) and low.startswith(head):
                    text = text[len(head) :].lstrip()
                    changed = True
                    break
            if changed:
                break
    if text.lower() in lowered:
        return ""
    return text


def document_title(title, site_name, aliases=()):
    """The <title> of a public page: its name, the separator, the site name.

    ``aliases`` are other spellings an older page may have suffixed by hand
    (the product's folder name, SITE_NAME from the config before the admin
    renamed the site). A title that opens with the site name, as the home
    page's "Site — tagline" does, is already complete and is kept whole.
    """
    site = plain(site_name).strip()
    text = _trim(plain(title))
    if not site:
        return text
    names = [site, *aliases]
    low = text.lower()
    for name in _names(names):
        if any(low.startswith(name + sep) for sep in SEPARATORS):
            return text
    name = page_name(text, names)
    return f"{name}{SEPARATOR}{site}" if name else site
