"""The page a reader gets for an address that does not exist.

Flask looks for a template in the product's own folder before it looks in
any feature, and every product scaffolded before the theme had error pages
ships a ``404.html`` of its own: a bare page in English, with a stylesheet
and an icon from a static folder the public site never uses, and none of
the copy the Appearance panel offers to edit. Whichever of the framework
or the product's ``errors.py`` answered, it rendered that file by name, so
the themed ``errors/404.html`` was never shown.

So the theme answers the 404 itself. Its handler is registered from
``init_feature``, which runs after the framework has registered the
product's, and a handler registered later for the same error replaces the
earlier one. What the reader gets is the public shell with the product's
skin, in the language in force, saying what the Appearance panel says.
Nothing in the product changes, and a product that wants a page of its own
still shadows ``errors/404.html`` in its templates, since the handler
renders by name and Flask finds the product's copy first.

If that page cannot be rendered for any reason, the reader gets the plain
answer Werkzeug gives for a missing address rather than a server error.
"""

from flask import render_template


def handle_404(app, e):
    """Render the themed 404.

    Same signature as the ``handle_404`` a product declares in its
    ``errors.py``, so a product may point its own handler here as well.
    """
    app.logger.warning("Page Not Found: %s", str(e))
    return render_template("errors/404.html"), 404


def register_error_pages(app):
    """Make the themed 404 the one the product serves."""

    def not_found(e):
        try:
            return handle_404(app, e)
        except Exception:
            app.logger.exception("The themed 404 page could not be rendered")
            return e.get_response()

    app.register_error_handler(404, not_found)
