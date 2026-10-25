// What the SPLENT preset does not set for this feature: Inter's licence,
// the SIL Open Font License, served beside the font files the build copies
// from @fontsource-variable/inter (assets/css/inter.css names them), as
// the licence asks of every copy of the fonts.
const CopyPlugin = require("copy-webpack-plugin");

module.exports = {
  plugins: [
    new CopyPlugin({
      patterns: [
        {
          from: "node_modules/@fontsource-variable/inter/LICENSE",
          to: "assets/inter.LICENSE.txt",
          toType: "file",
        },
      ],
    }),
  ],
};
