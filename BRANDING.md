# Branding — desktop‑2fa

The Windows application uses the approved artwork in
[`src/desktop_2fa/app/resources/`](src/desktop_2fa/app/resources/):
`desktop2fa.ico` for Windows packaging and `desktop2fa.png` for the application.
Store tiles are generated from the existing approved artwork; see the
[MSIX asset notes](packaging/msix/Assets/README.md).

The website is maintained separately at [desktop-2fa.org](https://desktop-2fa.org/).
The palette and SVG variants below describe the earlier website identity, not
additional files shipped in this application repository.

## Historical website logo variants
- `logo-outline.svg` — primary logo
- `logo-filled.svg` — alternative icon-style version
- `logo-mono.svg` — monochrome version for dark/light backgrounds
- `logo-horizontal.svg` — logo + wordmark

## Website palette reference
- Primary: #58a6ff
- Secondary: #1f6feb
- Background: #0d1117
- Surface: #161b22
- Border: #21262d
- Text: #c5cdd8

## Usage Guidelines
- Keep the logo on dark backgrounds when possible.
- Do not stretch or distort the logo.
- Maintain clear space equal to half the logo height.
- Use the outline version as the default.
- Use the monochrome version when color is not available.

## Historical website asset names

The earlier site specification used a `/public/` directory with these names.
That directory and these SVG variants are not present in this repository; do
not use these names as application resource paths:
- `logo-outline.svg`
- `logo-filled.svg`
- `logo-mono.svg`
- `logo-horizontal.svg`
- `favicon.svg`
- `og-image.svg`
