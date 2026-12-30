from splent_framework.blueprints.base_blueprint import create_blueprint
from splent_io.splent_feature_theme.tokens import (
    font_stylesheet,
    get_tokens,
    tokens_to_css,
)

theme_bp = create_blueprint(__name__)


def init_feature(app):
    # The theme's base stylesheet loads first (order 0) so feature and skin
    # assets cascade on top of it. Declared through the asset registry like
    # every other feature — no hardcoded <link> in the shell.
    from splent_framework.assets.asset_registry import register_asset

    register_asset(
        "css", "theme.assets", order=0, subfolder="css", filename="public.css"
    )
    # Reading chrome for code blocks: the language, and a button that
    # copies. Registered by the shell rather than by a content feature,
    # because every feature that renders markdown gets code blocks and none
    # of them should ship their own copy button.
    register_asset(
        "js", "theme.assets", order=0, subfolder="js", filename="code_blocks.js"
    )
    # Header-offset variable and the shared lightbox: rich-text images and
    # anything marked data-lightbox open full-screen. Shell-owned for the
    # same reason as the copy button, every content feature benefits and
    # none should ship its own.
    register_asset(
        "js", "theme.assets", order=0, subfolder="js", filename="lightbox.js"
    )
    # Countdown to a date. Any block that renders .countdown[data-target]
    # (the home hero, an edition page) gets a live timer without shipping
    # its own script; the markup contract is documented in the file.
    register_asset(
        "js", "theme.assets", order=0, subfolder="js", filename="countdown.js"
    )
    # The 404 page. Registered here, after the framework registered the
    # product's, so the public shell answers instead of the bare page every
    # older product still ships; see errors.py for why the template alone
    # was not enough.
    from splent_io.splent_feature_theme.errors import register_error_pages

    register_error_pages(app)
    _register_menu()


def _register_menu():
    """The editors' entries in the application shell's Administration section.

    No roles here: each entry takes the ones role_required gives its screen
    (splent_framework.roles.ADMIN_ROLES), so the menu and the gate cannot disagree. The
    layout.authenticated_sidebar hooks in hooks.py draw the same two entries
    for the shells that still render slots; they stay for one minor while
    the products move to the registry, and a shell draws one or the other,
    never both.
    """
    from flask_babel import lazy_gettext as _l
    from splent_framework.nav.menu_registry import register_menu_item

    register_menu_item(
        "theme_appearance",
        _l("Appearance"),
        endpoint="theme.admin_appearance",
        icon="sliders",
        section="admin",
        order=40,
    )
    register_menu_item(
        "theme_menus",
        _l("Menus"),
        endpoint="theme.admin_menus",
        icon="menu",
        section="admin",
        order=50,
    )


def _make_render_block():
    from flask import render_template
    from markupsafe import Markup

    def render_block(name, **context):
        """Render a composable theme block: templates/blocks/<name>.html.

        Returns Markup so the rendered HTML is injected as-is (not escaped) when
        used as {{ render_block('hero', …) }} inside autoescaped templates.
        """
        return Markup(render_template(f"blocks/{name}.html", **context))

    return render_block


_ICON_FILES = (
    ("favicon.ico", "icon", "image/x-icon", ""),
    ("favicon.svg", "icon", "image/svg+xml", ""),
    ("favicon-32.png", "icon", "image/png", "32x32"),
    ("favicon-192.png", "icon", "image/png", "192x192"),
    ("favicon-512.png", "icon", "image/png", "512x512"),
    ("apple-touch-icon.png", "apple-touch-icon", "image/png", "180x180"),
)


def _shipped_icons(app):
    """The icon files present in the product's static folder, in link order."""
    import os

    folder = app.static_folder
    if not folder:
        return []
    out = []
    for name, rel, mime, sizes in _ICON_FILES:
        if os.path.exists(os.path.join(folder, name)):
            out.append({"file": name, "rel": rel, "type": mime, "sizes": sizes})
    return out


def inject_context_vars(app):
    """Expose design tokens, the block renderer and the product's site config.

    `site` (name/tagline/nav/social) comes from PRODUCT-level config
    (`app.config['SITE_*']`), so the theme never hardcodes a product name —
    each product is its own website.
    """
    import os

    from flask_babel import lazy_gettext as _l

    try:
        from flask_babel import gettext as _translate
    except Exception:

        def _translate(s):
            return s

    from splent_framework.i18n import localized
    from splent_framework.services.service_locator import service_proxy

    def _s(key, default):
        # runtime setting (admin Appearance editor) -> product config -> default
        try:
            v = service_proxy("SettingsService").get(key, None)
            return v if v not in (None, "") else default
        except Exception:
            return default

    tokens = get_tokens(app)
    # Compose the main nav from the INSTALLED features (each declares its entry
    # via register_nav_item) reconciled with the admin Menus editor's runtime
    # override (order / visibility / label + custom links). Falls back to legacy
    # SITE_NAV. Labels are translated to follow the active locale.
    from splent_io.splent_feature_theme.nav import compose_footer_nav, compose_nav

    nav = compose_nav(app, _translate)
    # The footer links row is admin-managed too (Menus editor, key
    # site_footer_nav) but custom links only, so there is no reconciliation.
    # The shell renders it before the social list and skips it when empty.
    footer_nav = compose_footer_nav(app, _translate)

    # {{ auto_breadcrumb(page_title, mode) }} — the derived trail for the
    # current request, or None when the mode hides it there. Bound to the
    # composed nav above, so a menu rename in the admin renames the crumbs
    # too. The shell calls it only when the page passed no explicit
    # `breadcrumb`; that one always wins.
    from splent_io.splent_feature_theme.breadcrumbs import build_trail
    from splent_io.splent_feature_theme.titles import document_title

    # Other spellings of the site an older page may have suffixed its title
    # with by hand: SITE_NAME from the config (the admin may have renamed the
    # site since) and the product's folder name ({{ SPLENT_APP }}).
    site_aliases = [
        a for a in (app.config.get("SITE_NAME"), os.getenv("SPLENT_APP")) if a
    ]

    def auto_breadcrumb(page_title, mode="deep"):
        from flask import request

        return build_trail(
            request.path,
            page_title,
            nav,
            mode,
            site_names=[site["name"], *site_aliases],
        )

    # {{ site_title(page_title) }} — the shell's one title format, the page's
    # name then the site name (see titles.py). Pages name only themselves.
    def site_title(page_title):
        return document_title(page_title, site["name"], site_aliases)

    site = {
        "name": _s(
            "site_name",
            app.config.get("SITE_NAME") or os.getenv("SPLENT_APP") or "Site",
        ),
        # A sentence, so it can be written per language: "es:Hola|en:Hello".
        "tagline": localized(_s("site_tagline", app.config.get("SITE_TAGLINE", ""))),
        "nav": nav,
        "footer_nav": footer_nav,
        "social": app.config.get("SITE_SOCIAL", []),
        "event": app.config.get("SITE_EVENT", {}),
        "sponsors": app.config.get("SITE_SPONSORS", []),
        "logo": _s("site_logo", app.config.get("SITE_LOGO", "")),
        "gallery": app.config.get("SITE_GALLERY", []),
        "hero_eyebrow": app.config.get("SITE_HERO_EYEBROW", ""),
        "hero_actions": app.config.get("SITE_HERO_ACTIONS", []),
        "highlights_title": app.config.get("SITE_HIGHLIGHTS_TITLE", ""),
        "highlights": app.config.get("SITE_HIGHLIGHTS", []),
        # The product's words when it says some, else these in the page's
        # language: a Spanish default greeted every English page.
        "sponsors_title": app.config.get("SITE_SPONSORS_TITLE") or _l("Sponsors"),
        "gallery_title": app.config.get("SITE_GALLERY_TITLE") or _l("Gallery"),
        "cta": app.config.get("SITE_CTA", {}),
    }
    # Open Graph image: opt-in by shipping static/og.png with the product.
    # The shell emits og:image (and upgrades the twitter card) only when the
    # file is really there; the theme never fabricates one.
    site["og_image"] = bool(
        app.static_folder and os.path.exists(os.path.join(app.static_folder, "og.png"))
    )
    # Icons: the shell links whichever of these the product ships in its
    # static folder, so a product with a real logo just drops the files
    # (favicon.ico, favicon-32.png, favicon-192.png, apple-touch-icon.png,
    # favicon-512.png) and never edits a template; favicon.svg alone still
    # works as before. Checked once per request; the folder is small.
    site["icons"] = _shipped_icons(app)
    try:
        from flask_babel import get_locale as _get_locale

        site["locale"] = str(
            _get_locale() or app.config.get("BABEL_DEFAULT_LOCALE", "en")
        )
    except Exception:
        site["locale"] = app.config.get("BABEL_DEFAULT_LOCALE", "en")
    site["locales"] = app.config.get("BABEL_SUPPORTED_LOCALES", ["en"])
    from splent_io.splent_feature_theme.flashes import page_shows_flash

    return {
        "theme_tokens": tokens,
        "theme_tokens_css": tokens_to_css(tokens),
        "theme_font_stylesheet": font_stylesheet,
        "render_block": _make_render_block(),
        "auto_breadcrumb": auto_breadcrumb,
        "site_title": site_title,
        "page_shows_flash": page_shows_flash,
        "site": site,
    }
