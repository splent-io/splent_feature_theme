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


# ── Contrast (UXA-66) ─────────────────────────────────────────────────────────

#: The least contrast text needs to be read (WCAG 2.2, 1.4.3, AA).
MIN_TEXT_CONTRAST = 4.5


def N_(message: str) -> str:
    """Mark a message for the catalog; it is translated where it is shown."""
    return message


#: What a reader reads in these colours: (foreground, background, what it
#: is). A field's name stands for its colour; "#ffffff" is the white the
#: buttons write on the primary colour.
READ_PAIRS = (
    ("brand_text", "brand_bg", N_("Text on the background")),
    ("brand_heading", "brand_bg", N_("Headings on the background")),
    ("#ffffff", "brand_primary", N_("White on the primary colour, as on buttons")),
    (
        "brand_primary",
        "brand_bg",
        N_("The primary colour on the background, as links"),
    ),
    ("brand_text", "brand_surface", N_("Text on the surface, as in cards")),
)


def _luminance(colour: str) -> float | None:
    text = _colour(colour)
    if not (text.startswith("#") and len(text) == 7):
        return None
    try:
        channels = [int(text[i : i + 2], 16) / 255 for i in (1, 3, 5)]
    except ValueError:
        return None
    linear = [
        c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in channels
    ]
    return 0.2126 * linear[0] + 0.7152 * linear[1] + 0.0722 * linear[2]


def contrast(foreground: str, background: str) -> float | None:
    """The WCAG contrast ratio of two colours (1 to 21), or None for one
    that is not a six-digit hex colour."""
    one, other = _luminance(foreground), _luminance(background)
    if one is None or other is None:
        return None
    light, dark = max(one, other), min(one, other)
    return (light + 0.05) / (dark + 0.05)


def contrast_problems(values: dict) -> list[tuple[str, float]]:
    """The pairs of READ_PAIRS whose contrast is under MIN_TEXT_CONTRAST
    with ``values`` (field -> colour), as (what, ratio rounded to one
    decimal)."""
    problems = []
    for front, back, what in READ_PAIRS:
        ratio = contrast(values.get(front, front), values.get(back, back))
        if ratio is not None and ratio < MIN_TEXT_CONTRAST:
            problems.append((what, round(ratio, 1)))
    return problems
