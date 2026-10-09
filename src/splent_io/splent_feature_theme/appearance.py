"""The Appearance editor's fields: what the form shows and what a Save keeps.

The form is filled in with what is in force, and for a field nobody has
set in the panel that is the product's or the skin's value: the skin's
colours, the header and breadcrumb choices of the product's environment.
Writing all of it back on Save made every one of them a panel override, so
a later release of the skin could change its colours and the site would
never show it. One Save with nothing touched in the marketplace rehearsal
wrote nine such rows.

So a Save stores only what the admin changed, the way the settings panel
does: a field posted as it was shown writes nothing, and one set back to
what the product says clears the override that was there.
"""

from splent_io.splent_feature_theme.tokens import base_tokens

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

# Colour fields and the design token each one overrides.
COLOUR_FIELDS = {
    "brand_primary": "primary",
    "brand_accent": "accent",
    "brand_bg": "bg",
    "brand_surface": "surface",
    "brand_text": "text",
    "brand_heading": "heading",
}


def appearance_defaults(app) -> dict:
    """What each field shows when the panel has stored nothing for it.

    The same fallbacks the public shell uses, so "as shown" and "in force"
    are one thing. The form renders ``setting(key, defaults[key])``.
    """
    config = app.config
    tokens = base_tokens(app)
    defaults = {field: "" for field in APPEARANCE_FIELDS}
    defaults["site_brand_mode"] = str(config.get("SITE_BRAND_MODE") or "both")
    defaults["site_logo_size"] = str(config.get("SITE_LOGO_SIZE") or "40")
    defaults["site_breadcrumbs"] = str(config.get("SITE_BREADCRUMBS") or "deep")
    for field, token in COLOUR_FIELDS.items():
        defaults[field] = _colour(tokens.get(token))
    return defaults


def _colour(value) -> str:
    """A colour spelled the way a colour input reads and posts it.

    The input takes and sends lowercase six-digit hex only. Handed the
    ``#fff`` a skin may write, it shows black and posts ``#000000``, so a
    short or uppercase token is spelled out (``#FFF`` is ``#ffffff``).
    Anything else is returned as written.
    """
    text = str(value or "").strip()
    if text.startswith("#") and len(text) in (4, 7):
        text = text.lower()
        if len(text) == 4:
            text = "#" + "".join(ch * 2 for ch in text[1:])
    return text


def _comparable(field: str, value) -> str:
    """A value spelled the way the form posts it."""
    if field in COLOUR_FIELDS:
        return _colour(value)
    return str(value or "").strip()


def appearance_changes(posted, defaults: dict, stored: dict) -> dict:
    """The settings a Save writes: only what the admin changed.

    ``posted`` is the submitted form, ``defaults`` what each field shows
    with nothing stored (``appearance_defaults``) and ``stored`` the
    settings already saved. A field left as the product says writes nothing,
    or clears an override that is there; a field the post does not carry is
    left alone.
    """
    changes = {}
    for field in APPEARANCE_FIELDS:
        if field not in posted:
            continue
        value = str(posted.get(field) or "").strip()
        if _comparable(field, value) == _comparable(field, defaults.get(field, "")):
            if stored.get(field):
                changes[field] = ""
            continue
        changes[field] = value
    return changes
