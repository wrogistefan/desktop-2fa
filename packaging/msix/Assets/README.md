# MSIX artwork inputs

The build generates these PNG assets from the approved, hash-pinned
`src/desktop_2fa/app/resources/desktop2fa.png` into private staging:

- `StoreLogo.png`: 50 × 50 pixels.
- `Square150x150Logo.png`: 150 × 150 pixels.
- `Square44x44Logo.png`: 44 × 44 pixels.

These are base-scale manifest assets. Add scale/target-size variants after shell
testing. Scaling preserves aspect ratio, colors and transparency, with no crop.
Store listing screenshots and promotional artwork are separate Partner Center
inputs. This README is never included in the MSIX payload.

If the approved source logo changes, update `LOGO_HASH` in
`scripts/windows_msix.py` to its newly reviewed SHA256; do not bypass the pin.
