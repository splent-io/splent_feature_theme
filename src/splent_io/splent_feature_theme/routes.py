import json
from urllib.parse import urlsplit, urlunsplit

from flask import (
    Response,
    current_app,
    flash,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
from flask_babel import gettext as _

from splent_io.splent_feature_theme import theme_bp
from splent_framework.decorators.decorators import role_required
from splent_framework.services.service_locator import service_proxy

# Appearance and menus are the public face of the site, so editing them is
# for administrators, not for every account that can sign in.
PANEL_ROLES = ("admin",)

# Setting keys edited by the Appearance editor (the Customizer analogue).
APPEARANCE_FIELDS = [
    "site_name",
    "site_tagline",
    "site_logo",
    "site_brand_mode",
    "site_logo_size",
    "site_breadcrumbs",
    "site_404_title",
    "site_404_text",
    "site_404_cta",
    "brand_primary",
    "brand_accent",
    "brand_bg",
    "brand_surface",
    "brand_text",
    "brand_heading",
]


@theme_bp.route("/robots.txt", methods=["GET"])
def robots_txt():
    """robots.txt for the public site: everything is crawlable.

    The Sitemap line appears only when the product's derivation actually
    serves one. The check is against ``current_app.view_functions`` at
    request time, so the theme never imports the courses feature and a
    product without it simply gets the plain allow-all file.
    """
    lines = ["User-agent: *", "Allow: /"]
    if "courses.sitemap" in current_app.view_functions:
        lines.append("Sitemap: " + url_for("courses.sitemap", _external=True))
    return Response("\n".join(lines) + "\n", mimetype="text/plain")


def back_to(referrer, host):
    """Where the language switcher sends the reader back to.

    The path and query of the referer when it names this host, else the
    home. Only those two parts survive, so the answer is an address on this
    site whatever the header said. A referer is whatever the client chose to
    send, and following it as it came made /lang/<code> a door to any
    address someone put in a link.
    """
    if not referrer:
        return "/"
    parts = urlsplit(referrer)
    if parts.netloc and parts.netloc.lower() != (host or "").lower():
        return "/"
    path = parts.path or "/"
    # A path that does not start with one slash, or starts with two, is
    # read by a browser as another host; so is a backslash on some.
    if not path.startswith("/") or path.startswith("//") or "\\" in path:
        return "/"
    return urlunsplit(("", "", path, parts.query, ""))


@theme_bp.route("/lang/<code>", methods=["GET"])
def set_language(code):
    """Language switcher: store the chosen locale in the session (read back by
    the framework's LocaleManager) and return to the previous page, provided
    that page is on this site."""
    supported = current_app.config.get("BABEL_SUPPORTED_LOCALES", ["en"])
    if code in supported:
        session["locale"] = code
    return redirect(back_to(request.referrer, request.host))


@theme_bp.route("/admin/appearance", methods=["GET", "POST"])
@role_required(*PANEL_ROLES)
def admin_appearance():
    """The Appearance editor — the WordPress Customizer analogue.

    Edits the site identity (name/tagline/logo) and the brand color tokens,
    persisting them via SettingsService. The theme reads these keys back, so
    changes apply immediately on the next render.
    """
    if request.method == "POST":
        values = {field: request.form.get(field, "") for field in APPEARANCE_FIELDS}
        service_proxy("SettingsService").set_many(values)
        flash(_("Appearance updated."), "success")
        return redirect(url_for("theme.admin_appearance"))

    return render_template("theme/admin/appearance.html")


@theme_bp.route("/admin/menus", methods=["GET", "POST"])
@role_required(*PANEL_ROLES)
def admin_menus():
    """The Menus editor — composes the main nav from INSTALLED features.

    SPL: the rows come from the features that registered a nav entry (so the
    menu tracks the product's derivation); the admin only reorders / hides /
    relabels them and may add custom external links. The override is stored
    under the ``site_nav`` setting and reconciled with the feature entries at
    render time.

    The same screen also edits the footer links row — custom links only, no
    feature reconciliation — stored under ``site_footer_nav`` and rendered by
    the public shell before the social list. One form saves both sections.
    """
    from splent_io.splent_feature_theme.nav import (
        editor_rows,
        footer_editor_rows,
        parse_footer_links,
        parse_override,
    )

    if request.method == "POST":
        override = parse_override(request.form)
        footer_links = parse_footer_links(request.form)
        service_proxy("SettingsService").set_many(
            {
                "site_nav": json.dumps(override, ensure_ascii=False),
                "site_footer_nav": json.dumps(footer_links, ensure_ascii=False),
            }
        )
        flash(_("Menu updated."), "success")
        return redirect(url_for("theme.admin_menus"))

    return render_template(
        "theme/admin/menus.html",
        rows=editor_rows(current_app),
        footer_rows=footer_editor_rows(current_app),
    )
