"""Messages a feature flashes before sending the reader to a public page.

The public shell rendered no flashed messages, so a flash() followed by a
redirect to a public page was never seen; a signup that ends on the home
page said nothing at all. The shell now shows them under the header, styled
like the rest of the site, unless the page already shows them itself.

These render public_base.html inside a request, because a product's own
error pages (the 404 of the scaffold, for example) do not use this layout.
"""

from flask import flash, render_template, render_template_string


def _render_with(test_app, *messages):
    with test_app.test_request_context("/somewhere"):
        for category, message in messages:
            flash(message, category)
        return render_template("public_base.html")


def test_a_flashed_message_appears_on_a_public_page(test_app):
    html = _render_with(test_app, ("success", "Your account is waiting for approval."))

    assert 'class="container site-flashes"' in html
    assert (
        '<div class="alert alert-success" role="status">'
        "Your account is waiting for approval.</div>" in html
    )


def test_an_error_is_announced_at_once(test_app):
    html = _render_with(test_app, ("danger", "That did not work."))

    assert (
        '<div class="alert alert-danger" role="alert">That did not work.</div>' in html
    )


def test_an_unknown_category_is_shown_as_information(test_app):
    html = _render_with(test_app, ("message", "Plain flash."))

    assert '<div class="alert alert-info" role="status">Plain flash.</div>' in html


def test_a_message_is_escaped(test_app):
    html = _render_with(test_app, ("info", "<script>x()</script>"))

    assert "<script>x()</script>" not in html
    assert "&lt;script&gt;x()&lt;/script&gt;" in html


def test_no_messages_no_markup(test_app):
    html = _render_with(test_app)

    assert "site-flashes" not in html


def test_a_page_that_shows_its_own_messages_does_not_get_them_twice(test_app):
    """A contact form or a login page rendering the flashes in its own box
    keeps doing so; the shell leaves those messages out."""
    page = (
        '{% extends "public_base.html" %}{% block content %}'
        "{% for category, message in get_flashed_messages(with_categories=true)"
        " if category == 'success' %}"
        '<p class="own-box">{{ message }}</p>{% endfor %}'
        "{% endblock %}"
    )
    with test_app.test_request_context("/somewhere"):
        flash("Thanks, we will write back.", "success")
        flash("Shown by the shell only.", "info")
        html = render_template_string(page)

    assert html.count("Thanks, we will write back.") == 1
    assert '<p class="own-box">Thanks, we will write back.</p>' in html
    # The page left this one out of its box, so the shell shows it.
    assert html.count("Shown by the shell only.") == 1
    assert '<div class="alert alert-info" role="status">' in html


def test_a_page_without_a_content_block_still_renders(test_app):
    page = '{% extends "public_base.html" %}{% block hero %}<h1>Hero only</h1>{% endblock %}'
    with test_app.test_request_context("/somewhere"):
        html = render_template_string(page)

    assert "<h1>Hero only</h1>" in html


def test_the_same_words_in_the_page_copy_do_not_hide_the_message(test_app):
    page = (
        '{% extends "public_base.html" %}{% block content %}'
        "<p>Your profile was Saved. Welcome back.</p>{% endblock %}"
    )
    with test_app.test_request_context("/somewhere"):
        flash("Saved", "success")
        html = render_template_string(page)

    assert '<div class="alert alert-success" role="status">Saved</div>' in html


def test_a_box_that_puts_the_message_on_its_own_line_counts_as_shown(test_app):
    page = (
        '{% extends "public_base.html" %}{% block content %}'
        "{% for category, message in get_flashed_messages(with_categories=true) %}"
        '<div class="own-box">\n    {{ message }}\n</div>{% endfor %}'
        "{% endblock %}"
    )
    with test_app.test_request_context("/somewhere"):
        flash("Thanks, we will write back.", "success")
        html = render_template_string(page)

    assert html.count("Thanks, we will write back.") == 1
    assert "site-flashes" not in html
