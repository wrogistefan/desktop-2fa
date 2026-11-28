# Synthetic transfer v1 fixtures

`offer-vectors.json` is an unchanged Git-blob copy from
`wrogistefan/desktop-2fa-watch`, commit `00fa84c57afae84160b3888851cd39704c8e2446` (local reviewed main before
optional packaging PR #80), path
`app/src/test/resources/transfer-v1/offer-vectors.json`.

SHA-256: `277557e4b17ebcadadd5ffd4bc5615120feaa1db4bebf8c9c5fc12c3e66b7286`.
The file contains 24 exact UTF-8 frame/digest/expected-account-or-error vectors.
All data is synthetic; one-byte secrets are deliberately weak public test data.
Never use them for actual 2FA. `-text` preserves the imported bytes across systems.

The Desktop tests execute the same records as Watch without regenerating their
expected results. Updates require a pinned-source/hash/diff review in both
repositories; copies do not synchronize. Additional hostile input and directional
schemas are exercised in `tests/test_transfer_protocol.py`. These fixtures do
not prove TLS, native, network, storage or paired-device interoperability.
