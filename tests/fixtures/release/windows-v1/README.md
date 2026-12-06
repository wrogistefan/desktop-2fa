# Synthetic Windows v1.0 acceptance inputs

These are **public test data**, unrelated to any real service or user. Do not
register these setup keys with real accounts, use them as a source of randomness
or import them into your only working vault. Use a disposable synthetic vault.
No encrypted historical fixture is generated or replaced here.

| File | Expected account | Algorithm | Digits | Period |
| --- | --- | --- | --- | --- |
| `synthetic-file.png` | `qr-png@example.invalid` | SHA1 | 6 | 30 s |
| `synthetic-file.jpg` | `qr-jpeg@example.invalid` | SHA512 | 8 | 45 s |
| `synthetic-clipboard.png` | `qr-clipboard@example.invalid` | SHA256 | 8 | 60 s |

All three use issuer **SYNTHETIC RC** and the RFC test bytes
`12345678901234567890`. Their public Base32 setup key is
`GEZDGNBVGY3TQOJQGEZDGNBVGY3TQOJQ`. For manual-entry testing, use a distinct name
such as `manual@example.invalid`, SHA1, six digits and 30 seconds. Passwords must
be chosen only for this disposable test; never use a real account/vault password.

Import the PNG and JPEG using **Import QR → Choose image**. For clipboard testing,
open `synthetic-clipboard.png`, explicitly copy its image pixels (or take a crop
containing only its QR using Windows Snipping Tool), then choose **Paste image**.
Copying the file in Explorer is not the same as copying image pixels. Review
the expected labels/code settings before entering the vault password to save.

The images were generated with zxing-cpp 3.2.1 / Qt 6.12.1 and independently
decoded through the application's `read_image` / `decode_image` path before
handoff. [manifest.json](manifest.json) records image SHA256 and expected public
parameters. This confirms fixture decoding, not clean-machine GUI import or
an installed release acceptance result. Do not include generated codes, setup
images, passwords or real vaults in a support report.

Follow the [candidate checklist](../../../../docs/release-v1.0.md) for the actual
installed acceptance campaign. These assets belong alongside, not inside, the
Windows application payload or installer inventory.
