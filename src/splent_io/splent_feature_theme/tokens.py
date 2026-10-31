"""Design tokens for the theme engine.

A product (or a `skin` refinement feature) sets ``THEME_TOKENS`` in app.config to
override the neutral defaults. The public shell renders these as CSS custom
properties (``:root { --brand-* }``), so reskinning a product means changing
tokens — not rewriting CSS. This is what replaces the old "one css and that's it".
"""

import re

from markupsafe import Markup

#: The font_url that draws Inter as the theme serves it itself (assets/dist,
#: from @fontsource-variable/inter, the files Google Fonts serves), the
#: default: no page of the public shell asks another site for its face.
#: It names theme's "fonts" entry.
SELF_HOSTED_INTER = "theme:inter"

#: A font_url that names a feature's build entry instead of an address,
#: "<feature>:<entry>" (a skin's "skin_arcade:fonts"): the product serves
#: that face itself, from the feature's bundle.
_FEATURE_ENTRY = re.compile(r"^[a-z_]+:[a-z_]+$")

DEFAULT_TOKENS = {
    "primary": "#6366f1",
    "primary_contrast": "#ffffff",
    "accent": "#10b981",
    "bg": "#ffffff",
    "surface": "#f8fafc",
    "text": "#1f2933",
    "heading": "#0f172a",
    "muted": "#64748b",
    "border": "#e5e9f0",
    "radius": "14px",
    "container": "1140px",
    "font_body": "'Inter', system-ui, sans-serif",
    "font_heading": "'Inter', system-ui, sans-serif",
    "font_display": "'Inter', system-ui, sans-serif",
    "font_url": SELF_HOSTED_INTER,
}

# token key -> CSS custom property name (font_url is not a CSS var)
_CSS_VAR = {
    "primary": "--brand-primary",
    "primary_contrast": "--brand-primary-contrast",
    "accent": "--brand-accent",
    "bg": "--brand-bg",
    "surface": "--brand-surface",
    "text": "--brand-text",
    "heading": "--brand-heading",
    "muted": "--brand-muted",
    "border": "--brand-border",
    "radius": "--brand-radius",
    "container": "--brand-container",
    "font_body": "--brand-font-body",
    "font_heading": "--brand-font-heading",
    "font_display": "--brand-font-display",
}


def font_entry(font_url) -> tuple[str, str] | None:
    """The (feature, entry) whose stylesheet FONT_URL names, or None when it
    is an address or empty. theme:inter is theme's own "fonts" entry."""
    if font_url == SELF_HOSTED_INTER:
        return "theme", "fonts"
    if isinstance(font_url, str) and _FEATURE_ENTRY.match(font_url):
        feature, entry = font_url.split(":")
        return feature, entry
    return None


def font_stylesheet(tokens) -> Markup:
    """What loads the face of TOKENS, for a page's <head>.

    The stylesheet of a feature's build entry when font_url names one
    (feature_style draws it, with the page's nonce), a <link> to font_url
    when it is an address, and nothing when it is empty. A feature the
    product does not have draws nothing, as feature_style does.
    """
    font_url = (tokens or {}).get("font_url")
    if not font_url:
        return Markup("")
    named = font_entry(font_url)
    if named is None:
        return Markup('<link rel="stylesheet" href="{}">').format(font_url)
    from splent_framework.assets.feature_assets import feature_style

    return feature_style(*named)


def base_tokens(app) -> dict:
    """The tokens the product and its skin set, before the admin panel.

    ``app.config['THEME_TOKENS']`` (product/skin) over DEFAULT_TOKENS. The
    Appearance editor compares against these to tell a colour the admin
    chose from one the skin already had.
    """
    tokens = dict(DEFAULT_TOKENS)
    overrides = (app.config.get("THEME_TOKENS") if app is not None else None) or {}
    tokens.update({k: v for k, v in overrides.items() if v is not None})
    return tokens


def get_tokens(app) -> dict:
    """Merge runtime settings over product/skin overrides over defaults.

    Order (highest wins): admin Appearance settings (``brand_*``) >
    ``app.config['THEME_TOKENS']`` (product/skin) > DEFAULT_TOKENS.
    """
    tokens = base_tokens(app)
    # Runtime overrides from the settings store (admin-editable Appearance).
    try:
        from splent_framework.services.service_locator import service_proxy

        svc = service_proxy("SettingsService")
        for tk in ("primary", "accent", "bg", "surface", "text", "heading"):
            v = svc.get(f"brand_{tk}", None)
            if v:
                tokens[tk] = v
    except Exception:
        pass
    return tokens


#: What a token's value may not hold: anything that would end the
#: declaration, the rule or the <style> element it is written into.
_UNSAFE_IN_CSS = re.compile(r"[<>{};\\]|/\*|\*/|[\r\n]")


def css_value_is_safe(value) -> bool:
    """Whether ``value`` can be written as a CSS custom property's value
    without leaving it (a colour, a length, a font list)."""
    return isinstance(value, str | int | float) and not _UNSAFE_IN_CSS.search(
        str(value)
    )


def tokens_to_css(tokens: dict) -> Markup:
    """Render tokens as a ``:root { --brand-*: ... }`` declaration block.

    Markup, for the page's <style>: a value that could leave its
    declaration (one the admin panel stored, most likely) is left out, so
    the block is safe whatever the tokens hold."""
    lines = [
        f"  {_CSS_VAR[k]}: {tokens[k]};"
        for k in _CSS_VAR
        if k in tokens and css_value_is_safe(tokens[k])
    ]
    # Every value passed css_value_is_safe above.
    return Markup(
        ":root {\n" + "\n".join(lines) + "\n}"
    )  # splent: allow markup-from-string
