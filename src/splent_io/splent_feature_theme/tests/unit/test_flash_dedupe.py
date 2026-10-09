"""When the public shell leaves a flashed message to the page.

A page that renders its own flashes (a contact form's box, the login form)
shows each one as the whole text of an element. Only that counts as already
shown: the same words inside a sentence of body copy do not, or the message
would silently vanish.
"""

from splent_io.splent_feature_theme.flashes import page_shows_flash


def test_a_message_in_its_own_box_is_shown():
    page = '<div class="alert alert-success">Thanks, we will write back.</div>'
    assert page_shows_flash(page, "Thanks, we will write back.")


def test_whitespace_around_the_message_still_counts():
    page = '<div class="alert">\n            Saved\n        </div>'
    assert page_shows_flash(page, "Saved")


def test_the_same_words_in_body_copy_do_not_count():
    page = "<p>Your profile was Saved. Welcome back to the site.</p>"
    assert not page_shows_flash(page, "Saved")
    assert not page_shows_flash(page, "Welcome")


def test_the_message_is_compared_escaped():
    page = "<div>Tom &amp; Jerry&#39;s &lt;b&gt;</div>"
    assert page_shows_flash(page, "Tom & Jerry's <b>")


def test_an_empty_page_shows_nothing():
    assert not page_shows_flash("", "Saved")
