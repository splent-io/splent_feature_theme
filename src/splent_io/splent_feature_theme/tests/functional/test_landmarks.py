"""What a keyboard or a screen reader finds in the public shell."""

import re

from flask import render_template_string

PAGE = (
    '{% extends "public_base.html" %}'
    "{% block hero %}<h1>Hero</h1>{% endblock %}"
    "{% block content %}<p>Page</p>{% endblock %}"
)


def _render(test_app, **config):
    with test_app.test_request_context("/somewhere"):
        old = {key: test_app.config.get(key) for key in config}
        test_app.config.update(config)
        try:
            return render_template_string(PAGE)
        finally:
            test_app.config.update(old)


def test_the_first_link_skips_to_the_content(test_app):
    html = _render(test_app)
    first = re.search(r"<a\b[^>]*>", html[html.index("<body") :])[0]

    assert 'href="#content"' in first
    assert html.count('id="content"') == 1


def test_the_hero_is_part_of_the_main_content(test_app):
    html = _render(test_app)
    main = html[html.index("<main") : html.index("</main>")]

    assert html.count("<main") == 1
    assert "<h1>Hero</h1>" in main
    assert "<p>Page</p>" in main[main.index('class="site-main"') :]


def test_a_level_nobody_names_is_in_the_readers_language(monkeypatch):
    from splent_io.splent_feature_theme import breadcrumbs

    monkeypatch.setattr(
        breadcrumbs, "_", lambda text: {"Survey": "Encuesta"}.get(text, text)
    )

    trail = breadcrumbs.build_trail("/survey/opinion", "Opinion", [])

    assert [crumb["label"] for crumb in trail] == ["Home", "Encuesta", "Opinion"]
