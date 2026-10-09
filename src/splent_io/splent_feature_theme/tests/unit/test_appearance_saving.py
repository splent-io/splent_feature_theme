"""What the Appearance editor stores when somebody presses Save.

The form arrives filled in with what is in force: the skin's colours, the
product's header and breadcrumb choices. Storing all of that back turned
every value into a panel override. In the marketplace rehearsal one Save
with nothing touched wrote nine rows (site_brand_mode=both,
brand_primary=#1a73b2 and so on), and from then on a new release of the
skin could change its colours and nobody would see it.

So, like the settings panel, a field submitted as it was shown is not an
override: nothing is written for it, or an existing override is cleared.
"""

from types import SimpleNamespace

from splent_io.splent_feature_theme.appearance import (
    APPEARANCE_FIELDS,
    appearance_changes,
    appearance_defaults,
)
from splent_io.splent_feature_theme.tokens import DEFAULT_TOKENS


def _app(**config):
    return SimpleNamespace(config=config)


SKIN = {
    "primary": "#1A73B2",
    "accent": "#e9b71f",
    "bg": "#fff",
    "surface": "#f7f9fc",
    "text": "#2a3448",
    "heading": "#0a0f1a",
}


class TestWhatTheFormShowsWhenNothingIsStored:
    def test_every_field_has_a_default(self):
        assert set(appearance_defaults(_app())) == set(APPEARANCE_FIELDS)

    def test_colours_come_from_the_skin_not_from_the_panel(self):
        defaults = appearance_defaults(_app(THEME_TOKENS=SKIN))
        assert defaults["brand_accent"] == "#e9b71f"

    def test_colours_are_spelled_the_way_a_colour_input_reads_them(self):
        """Handed #fff, a colour input shows black and posts #000000."""
        defaults = appearance_defaults(_app(THEME_TOKENS=SKIN))
        assert defaults["brand_primary"] == "#1a73b2"
        assert defaults["brand_bg"] == "#ffffff"

    def test_colours_fall_back_to_the_theme(self):
        defaults = appearance_defaults(_app())
        assert defaults["brand_primary"] == DEFAULT_TOKENS["primary"]

    def test_header_and_trail_follow_the_product(self):
        defaults = appearance_defaults(
            _app(SITE_BRAND_MODE="text", SITE_LOGO_SIZE="56", SITE_BREADCRUMBS="all")
        )
        assert defaults["site_brand_mode"] == "text"
        assert defaults["site_logo_size"] == "56"
        assert defaults["site_breadcrumbs"] == "all"

    def test_header_and_trail_without_product_config(self):
        defaults = appearance_defaults(_app())
        assert defaults["site_brand_mode"] == "both"
        assert defaults["site_logo_size"] == "40"
        assert defaults["site_breadcrumbs"] == "deep"

    def test_free_text_starts_empty(self):
        defaults = appearance_defaults(_app())
        for key in ("site_name", "site_tagline", "site_logo", "site_404_title"):
            assert defaults[key] == ""


class TestWhatASaveStores:
    def _defaults(self):
        return appearance_defaults(_app(THEME_TOKENS=SKIN))

    def _as_shown(self, defaults):
        """What a browser posts for an untouched form: a colour input sends
        its value lowercased and in six digits."""
        posted = dict(defaults)
        posted["brand_primary"] = "#1a73b2"
        posted["brand_bg"] = "#ffffff"
        return posted

    def test_an_untouched_form_writes_nothing(self):
        defaults = self._defaults()
        assert appearance_changes(self._as_shown(defaults), defaults, {}) == {}

    def test_what_the_admin_changed_is_stored(self):
        defaults = self._defaults()
        posted = self._as_shown(defaults)
        posted["brand_accent"] = "#ff0000"
        posted["site_name"] = "SPLENT Marketplace"
        posted["site_breadcrumbs"] = "off"

        assert appearance_changes(posted, defaults, {}) == {
            "brand_accent": "#ff0000",
            "site_name": "SPLENT Marketplace",
            "site_breadcrumbs": "off",
        }

    def test_an_override_kept_as_it_was_is_stored_again(self):
        defaults = self._defaults()
        posted = self._as_shown(defaults)
        posted["brand_primary"] = "#00ff00"
        stored = {"brand_primary": "#00ff00"}

        assert appearance_changes(posted, defaults, stored) == {
            "brand_primary": "#00ff00"
        }

    def test_setting_a_field_back_to_the_default_clears_the_override(self):
        defaults = self._defaults()
        stored = {"brand_primary": "#00ff00", "site_brand_mode": "logo"}

        assert appearance_changes(self._as_shown(defaults), defaults, stored) == {
            "brand_primary": "",
            "site_brand_mode": "",
        }

    def test_emptying_a_text_field_clears_it(self):
        defaults = self._defaults()
        posted = self._as_shown(defaults)
        stored = {"site_404_title": "Not here"}

        assert appearance_changes(posted, defaults, stored) == {"site_404_title": ""}

    def test_an_empty_stored_row_is_not_rewritten(self):
        defaults = self._defaults()
        stored = {"site_name": "", "brand_primary": ""}

        assert appearance_changes(self._as_shown(defaults), defaults, stored) == {}

    def test_a_field_missing_from_the_post_is_left_alone(self):
        defaults = self._defaults()
        stored = {"site_tagline": "Find features"}

        assert appearance_changes({}, defaults, stored) == {}

    def test_surrounding_spaces_are_not_a_change(self):
        defaults = self._defaults()
        posted = self._as_shown(defaults)
        posted["site_logo_size"] = " 40 "

        assert appearance_changes(posted, defaults, {}) == {}
