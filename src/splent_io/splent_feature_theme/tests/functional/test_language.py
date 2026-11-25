"""Where the language switcher sends the reader back to.

It used to follow the Referer header as it came, which made /lang/<code> a
door to any address someone put in a link. Only a referer on this host is
followed now, and only its path and query.
"""

import pytest

from splent_io.splent_feature_theme.routes import back_to


@pytest.mark.parametrize(
    "referrer, expected",
    [
        (None, "/"),
        ("", "/"),
        ("http://localhost/courses/se101?x=1", "/courses/se101?x=1"),
        ("HTTP://LOCALHOST/courses", "/courses"),
        ("/courses", "/courses"),
        ("http://localhost", "/"),
        ("https://evil.example/phish", "/"),
        ("http://localhost@evil.example/phish", "/"),
        ("http://localhost.evil.example/phish", "/"),
        ("//evil.example/phish", "/"),
        ("http://localhost//evil.example", "/"),
        ("/\\evil.example", "/"),
        ("javascript:alert(1)", "/"),
        ("courses", "/"),
    ],
)
def test_back_to_stays_on_this_host(referrer, expected):
    assert back_to(referrer, "localhost") == expected


def test_a_same_host_referer_is_followed(test_client):
    response = test_client.get(
        "/lang/es", headers={"Referer": "http://localhost/courses/se101?x=1"}
    )

    assert response.status_code == 302
    assert response.headers["Location"] == "/courses/se101?x=1"


def test_a_referer_elsewhere_goes_home(test_client):
    response = test_client.get(
        "/lang/es", headers={"Referer": "https://evil.example/phish"}
    )

    assert response.status_code == 302
    assert response.headers["Location"] == "/"


def test_a_protocol_relative_referer_goes_home(test_client):
    response = test_client.get("/lang/es", headers={"Referer": "//evil.example/x"})

    assert response.headers["Location"] == "/"


def test_no_referer_goes_home(test_client):
    response = test_client.get("/lang/es")

    assert response.status_code == 302
    assert response.headers["Location"] == "/"
