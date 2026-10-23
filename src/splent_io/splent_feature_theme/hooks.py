"""Template hooks for splent_feature_theme.

The theme provides the PUBLIC shell (`public_base.html`) plus a library of
composable blocks under `templates/blocks/`. Features compose the public page by
injecting into these slots (declared in public_base.html):

    layout.head     — extra <head> tags
    layout.nav      — public navigation items (header)
    layout.hero     — hero section, full-width, above the content
    layout.footer   — footer columns / social links
    layout.scripts  — scripts before </body>

The theme registers nothing into the public slots by default — products and
content features compose the page. Skins refine the theme by overriding tokens
(THEME_TOKENS) and, if needed, block templates via [tool.splent.refinement].

Page titles are not a hook either. A page names only itself in its title
block, `{% block title %}{{ _("Product lines") }}{% endblock %}`, and the
shell writes "Product lines · Site name" into <title> and og:title, the one
format every public page shares (see titles.py). A suffix an older page
still writes by hand is recognised and never doubled.

Breadcrumbs are not a hook. The shell draws one under the header on its own:
Home, then every level of the address, named by the nav entry that points
at it when there is one (so the admin's Menus edits are honoured) and by the
segment itself otherwise, then the page's name. The Appearance
setting `site_breadcrumbs` governs where — "deep" (default) only on pages
two levels down or more, "all" on every page except the home, "off" never
(see breadcrumbs.py). A page that needs a richer trail — deeper hierarchies,
labels no URL segment carries — passes an explicit `breadcrumb` list, which
always wins over the automatic one whatever the mode says, and imports
nothing:

    return render_template(
        "courses/page.html",
        breadcrumb=[
            {"label": _("Courses"), "url": url_for("courses.index")},
            {"label": course.name, "url": course_url(course)},
            {"label": page.name, "url": None},
        ],
        ...,
    )

Each entry is a plain dict with a `label` and a `url` that may be None, in
reading order from the root down. The last entry is where the reader is: it is
rendered as text with aria-current, never as a link, whatever url it carries.
An intermediate entry with no url is a level that has no page of its own and
is rendered as text too.

What the feature gets back is blocks/breadcrumb.html: a nav with a translated
accessible name, an ordered list, separators drawn in CSS so a screen reader
does not read them out, truncation instead of a trail that wraps onto three
lines, and the colours of whichever skin the product installed.

In the admin shell, the theme contributes the "Appearance" editor (the
WordPress Customizer analogue) to the authenticated sidebar, and only for
the accounts the editors let in.
"""

from flask import request, url_for
from flask_babel import gettext as _
from flask_login import current_user

from splent_framework.hooks.template_hooks import register_template_hook
from splent_io.splent_feature_theme.routes import PANEL_ROLES


def _may_open_the_editors() -> bool:
    """Whether the signed-in account gets past the editors' gate.

    The same three questions ``role_required(*PANEL_ROLES)`` asks, so the
    sidebar never offers a door that answers 403: plain users and staff used
    to see both entries and be refused on click.
    """
    return bool(
        getattr(current_user, "is_authenticated", False)
        and getattr(current_user, "active", False)
        and getattr(current_user, "role", None) in PANEL_ROLES
    )


def appearance_admin_link():
    """Sidebar entry for the Appearance editor (the WP Customizer analogue)."""
    if not _may_open_the_editors():
        return ""
    active = (
        "active"
        if request.endpoint and request.endpoint == "theme.admin_appearance"
        else ""
    )
    return (
        f'<li class="sidebar-item {active}">'
        f'<a class="sidebar-link" href="{url_for("theme.admin_appearance")}">'
        '<i class="align-middle" data-feather="sliders"></i> '
        f'<span class="align-middle">{_("Appearance")}</span>'
        "</a>"
        "</li>"
    )


def menus_admin_link():
    """Sidebar entry for the Menus editor (composes the nav from features)."""
    if not _may_open_the_editors():
        return ""
    active = (
        "active" if request.endpoint and request.endpoint == "theme.admin_menus" else ""
    )
    return (
        f'<li class="sidebar-item {active}">'
        f'<a class="sidebar-link" href="{url_for("theme.admin_menus")}">'
        '<i class="align-middle" data-feather="menu"></i> '
        f'<span class="align-middle">{_("Menus")}</span>'
        "</a>"
        "</li>"
    )


# The same two entries are in the menu registry (see _register_menu in
# __init__.py). These hooks stay for one minor, for the shells that still
# render the slot instead of the registry.
register_template_hook("layout.authenticated_sidebar", appearance_admin_link)
register_template_hook("layout.authenticated_sidebar", menus_admin_link)
