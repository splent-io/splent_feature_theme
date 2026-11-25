"""What the site calls itself, read from the product's environment.

The shell has always taken these from ``app.config`` and nothing ever put
them there, so ``SITE_NAME=wiki.example.org`` in a product's .env changed
nothing and every product's header showed the package name instead:
``wiki_app``, which is what the code calls it and not what anybody types
into a browser.

Same shape as the language: a product's identity is configuration of the
product, and a feature that renders it has to read it from somewhere.

The runtime Appearance editor still wins over both. Order, from strongest:
the setting somebody typed in the admin panel, then this, then the package
name as a last resort so a product that says nothing still has a header.

The logo and the design tokens arrive the same way. A product could only set
them from Python, in a config.py of its own; now they are two lines of
[tool.splent.config], like the name. The panel still wins there too, for the
logo and for the six colours it edits.

[tool.splent.config_schema] in pyproject.toml declares each one's type. A
framework that reads it (1.22.0 and later) resolves them itself right after
inject_config, so every one is in app.config, at its default when nobody
set it: no name, tagline or logo, both in the brand, a 40 px logo, the trail
on deep pages and no tokens, which is what the shell falls back to when one
is missing. A value of the wrong type stops the start there. An older one
leaves them to this module, which sets only what the environment says.
"""

import json
import os

from splent_io.splent_feature_theme.tokens import DEFAULT_TOKENS


def inject_config(app):
    # The name in the header, the browser tab and the footer.
    site_name = os.getenv("SITE_NAME", "").strip()
    # The line under it, where a product has one.
    tagline = os.getenv("SITE_TAGLINE", "").strip()
    # How the header brand renders when the admin panel says nothing:
    # logo, text, or both; and the logo height in pixels.
    brand_mode = os.getenv("SITE_BRAND_MODE", "").strip()
    logo_size = os.getenv("SITE_LOGO_SIZE", "").strip()
    # Where the automatic breadcrumb trail appears when the admin panel
    # says nothing: deep, all, or off.
    breadcrumbs = os.getenv("SITE_BREADCRUMBS", "").strip()
    # The header logo, a path inside the product's static folder
    # (media/logos/logo.svg), which the shell hands to url_for('static').
    logo = os.getenv("SITE_LOGO", "").strip()
    # The palette and fonts over the theme's defaults, as a JSON object.
    raw_tokens = os.getenv("THEME_TOKENS", "").strip()

    values = {}
    if site_name:
        values["SITE_NAME"] = site_name
    if tagline:
        values["SITE_TAGLINE"] = tagline
    if brand_mode:
        values["SITE_BRAND_MODE"] = brand_mode
    if logo_size:
        values["SITE_LOGO_SIZE"] = logo_size
    if breadcrumbs:
        values["SITE_BREADCRUMBS"] = breadcrumbs
    if logo:
        values["SITE_LOGO"] = logo
    if raw_tokens:
        values["THEME_TOKENS"] = parse_tokens(raw_tokens)

    # setdefault rather than assignment: a product that sets these in its own
    # config.py has said something more specific than an environment default,
    # and this must not overwrite it.
    for key, value in values.items():
        app.config.setdefault(key, value)


def parse_tokens(raw: str) -> dict:
    """The design tokens a product wrote in THEME_TOKENS, checked.

    A JSON object of token name to CSS value, ``{"primary": "#287FB9"}``,
    with the names of ``tokens.DEFAULT_TOKENS``. Anything else stops the
    boot with a message that says what is wrong: a palette that does not
    parse, or a token with a misspelt name, would otherwise leave the site
    in the theme's default colours with nothing in the log to say why.

    Raises:
        ValueError: when the text is not such an object.
    """
    try:
        tokens = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise ValueError(
            f"THEME_TOKENS is not valid JSON ({exc}). Write it as an object "
            'of token name to CSS value, like {"primary": "#287FB9"}.'
        ) from None
    if not isinstance(tokens, dict):
        raise ValueError(
            "THEME_TOKENS must be a JSON object of token name to CSS value, "
            'like {"primary": "#287FB9"}.'
        )
    unknown = sorted(set(tokens) - set(DEFAULT_TOKENS))
    if unknown:
        raise ValueError(
            f"THEME_TOKENS names {', '.join(unknown)}, which the theme does not "
            f"have. The tokens are {', '.join(DEFAULT_TOKENS)}."
        )
    not_text = sorted(
        key for key, value in tokens.items() if not isinstance(value, str)
    )
    if not_text:
        raise ValueError(
            f"THEME_TOKENS gives {', '.join(not_text)} a value that is not a "
            'string. Every token is a CSS value in quotes, like "14px".'
        )
    return tokens
