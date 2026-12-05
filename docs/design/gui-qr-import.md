# Offline GUI QR import — issue #120

Status: file/clipboard inputs, zxing-cpp and the main-area layout approved by the
maintainer on 2026-12-04. Branch: `feat/gui-qr-import`; one PR closes #120.
Implementation and acceptance evidence are tracked in that issue and its PR.

## Contribution and approved interaction

Directly delivers the v1.0 requirement to add TOTP accounts from QR codes.
Choose **Import QR** above the unlocked account list, then **Choose image**
(PNG/JPEG) or **Paste image** (for example after Windows Snipping Tool).
Decode locally, preview editable service/account labels and read-only algorithm,
digits and period. Never display the image, URI or secret. Enter the vault password
and explicitly choose **Add account**. Reuse the normal add/save pipeline and
reveal the saved account. Cancel returns to the list without writing.

Multiple QR results are refused with a request to crop to one account. No first
result selection, batch import or partial success. Only existing `otpauth://totp`
rules are supported; HOTP and migration/batch QR payloads are refused. Cameras,
automatic screen capture, Watch, pairing, sync and networking are future work.

## Repository analysis and dependency order

1. Reuse `entry_service.parse_otpauth_url` and `VaultSession.add_account` without
   changing shared parser, vault formats, Argon2id, AES-GCM or CLI/Textual contracts.
2. Add a bounded PNG/JPEG reader and QR-only zxing-cpp decoder in a Qt worker.
3. Add the approved preview, explicit authentication and stale-session guards.
4. Translate the controls/errors into EN/PL/DE/IT/JA; preserve live input.
5. Test real synthetic QR images, failures, lifecycle and persistence; package
   and manually validate the Windows executable without Python before merging.

The GUI extra pins `zxing-cpp==3.2.1`. Its published Windows x64 wheels include
CPython 3.11 and CPython 3.12 stable ABI (usable by the 3.13 build). The Qt image
adapter avoids introducing Pillow, OpenCV or NumPy as runtime dependencies.
See [upstream Python bindings](https://github.com/zxing-cpp/zxing-cpp/tree/master/wrappers/python).
The PyInstaller preview copies zxing-cpp distribution metadata and its bundled
license directory; final installer-wide dependency/license inventory is release work.

## Input and secret-handling review

Image files are user-selected, regular files. Reject unsupported content even
when its filename ends in `.png`. Bound the actual read to 16 MiB, inspect PNG/JPEG
header dimensions before decompression, and allow at most 16 million pixels and
8192 pixels per side. Clipboard images get the same pixel limits. Read and decode
in a worker so the UI stays available. These bounds reduce resource exposure;
native image/QR parsers remain a dependency attack surface, not a sandbox.

Read provisioning bytes as strict UTF-8 and apply existing validation without
changing algorithm/digits/period. Only service/account labels are editable.
No upload, URL opening, temporary image, automatic clipboard monitoring or secret
logging. Clipboard access occurs only on **Paste image**. The app does not clear
the source image from Windows clipboard/history: users control that shared data.

Cancel, lock, navigation and close clear preview/password and invalidate pending
results. A late decoder cannot repopulate the form. Reject submission against a
replaced vault. Window close waits asynchronously for the decoder before destroying
Qt objects. Python/Qt/native code can retain memory copies; no guaranteed erasure.

Each save re-authenticates against the file, checks its encrypted revision and uses
the existing atomic writer. Wrong passwords, duplicates and known write failures
leave existing file contents intact. Conflict/uncertain publication requires a fresh
unlock. Lock/close cannot cancel a save already in progress. No crypto, format,
KDF or historical-fixture changes are needed; no migration is introduced.

## Verification

Use only generated synthetic QR accounts and temporary vaults. Cover real PNG/JPEG
decoding, missing/multiple QR, unsupported provisioning, corrupted/unsupported and
oversized images, parameter preservation, explicit confirmation, duplicate names,
wrong passwords, failed/conflicting writes, cancellation, stale worker results,
language changes, clipboard and native file dialog reentrancy. Run existing GUI
regressions and quality checks. Dependency metadata changes also select the existing
full CI matrix. Record exact outcomes in the PR rather than claiming unrun checks.

Native Windows screenshots and standalone test instructions accompany the preview.
Scaling, screen readers and final installer acceptance remain release-level checks.

## Native Windows previews

Captured with the Windows Qt platform, temporary preferences and synthetic
in-memory accounts at 1100×740. No personal vault or real setup QR was used.

![Choose or paste an image](gui-qr-source-pl.png)

![Review non-secret TOTP settings and confirm saving](gui-qr-preview-pl.png)
