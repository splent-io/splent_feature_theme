// The public shell's default face, Inter, self-hosted: its stylesheet
// (assets/css/inter.css) and, through it, the font files of
// @fontsource-variable/inter, which the build puts beside it. public_base.html
// draws the stylesheet with feature_style("theme", "fonts") while the
// product keeps the default font_url; this bundle runs nothing.
import "../css/inter.css";
