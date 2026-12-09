# Desktop transfer developer guide

This guide describes Desktop functionality, not a release or physical Watch
acceptance. The normative wire contract remains [v0.3](desktop-2fa-transfer-v0.3.md),
with JSON wire version 1. No vault migration is required.

## Architecture and export boundary

Entry points are Textual **Watch transfer / Ctrl+T** and Qt **Send accounts
to Watch** (unlocked vault) / **Temporary Watch transfer** (locked landing).
There is no transfer CLI. Export here means creating
an in-memory OFFER from explicitly selected unlocked-vault entries, not writing
an encrypted Desktop vault or plaintext interchange file. Select all eligible
rows to send a vault of up to 50 accounts; use separate selections for larger
vaults. An empty selection is refused. Unsupported legacy rows remain unchanged.

`transfer.source.Source` owns deep copies and selection identities. `protocol.source` checks
eligibility and duplicates before assigning random per-transfer/per-item IDs.
`codec` and `messages` provide the shared serialization and validation boundary;
there is no parallel export DTO/schema. `Session` revalidates OFFER bytes and
owns ordering, outcomes and identical retry. `Conversation` serializes effects
and authenticated stream input. `Transfer` owns the explicit LAN listener,
discovery, pairing, reconnect and cleanup. Screens render observations and send
local controls; they do not implement transport or cryptography.

## Data format and DTOs

Frames have a four-byte network-order unsigned length followed by strict UTF-8
JSON. Application payloads are bounded to 262144 bytes; preflight to 2048 bytes.
The OFFER envelope has exactly `v`, `type`, `transfer_id`, `accounts`; `v` is
integer 1 and `type` is `OFFER`. There must be 1–50 accounts.

Each account has exactly `item_id`, `kind`, `issuer`, `account`, `secret`,
`algorithm`, `digits`, `period`. Kind is `totp`; secret is canonical uppercase
unpadded Base32 encoding 1–128 bytes. Algorithms are SHA1/SHA256/SHA512, digits
6/8 and period an integer 1–86400 seconds. Names are bounded by UTF-8 byte length
and validated by the codec. The source builder normalizes eligible secret text
without changing the original stored entry or its TOTP parameters.

| Object | Role and trust boundary |
| --- | --- |
| `Account` | Parsed TOTP wire record; `to_wire()` preserves fields, but a direct constructor is not validation |
| `Offer` | Immutable exact payload and parsed accounts; SHA-256 is computed from bytes, never supplied by a caller |
| `Message` | Directionally validated message with copy-on-read dictionaries; direct construction is revalidated at consumption |
| `Row` | Escaped secret-free UI preview; identity belongs only to its source |
| `Event` / `Effect` | Generation-bound controller input/output proposals; sending is not proof of delivery |
| `Partition` | Validated added/skipped IDs; REVIEW is not durable success |
| `Snapshot` | Session observation, fixed protocol error code and outcome; no secrets |
| `Status` | Snapshot plus LAN endpoint, advertisement and orchestration problem |
| `CodePrompt` | Pairing participant/session IDs and absolute input deadline; no code |
| `Interface` / `Endpoint` | Candidate local IPv4 interface / listener address and port; not authenticated device identity |

Internal `_Completed` is a conversation scheduling signal, not a wire object.
Runtime owners (`Authenticated`, native channel, connection, listener and
advertisement) are resources, not serializable DTOs. Separate orchestration and
stream problem enums represent different failure layers and are deliberately
retained. A separate export model would duplicate the strict wire validators.

Serialization is compact UTF-8 JSON. Deserialization rejects duplicate keys,
unknown/missing fields, wrong types, excessive nesting and unsupported versions.
Do not reserialize an OFFER for digest matching or retries: whitespace and field
order affect its exact SHA-256. Receipt matching derives IDs and account
membership from payload bytes even if an Offer constructor was misused.
See [protocol details and fixtures](protocol-v1.md).

## Versioning and compatibility

Wire version, source-document revision, native profile and both vault formats
are independent. v1 rejects unknown fields and versions; it does not silently
strip extensions, downgrade or negotiate a weaker profile. A future v2 needs an
explicit codec/dispatch path, shared Watch vectors, bounded capabilities and
reviewed security/compatibility decisions. Keep existing v1 vectors immutable.
No stored vault changes, automatic migration or restart recovery are introduced.
`Snapshot.rejection_code` is an optional trailing observation field (default
None), preserving existing positional constructors. It carries a fixed enum,
not parser or peer text, and never changes outcome semantics.

## Security and Watch integration

Follow the [threat model](security.md). A digest correlates exact bytes; it is not
an authentication mechanism. Incoming metadata, discovery labels, IDs and peer
claims are untrusted. Only the exact native PAKE/full TLS profile permits account
frames. Receipt IDs/digest/partition must match the frozen OFFER. A trusted peer
can still lie about storage; Desktop cannot inspect Watch durability remotely.
No password, Desktop vault file, plaintext export file or receipt journal is sent
or created. Errors use fixed text, not payload values. Invalid input ends the
session and drops its OFFER; if bytes may have been delivered, the outcome stays
unknown. ERROR/REVIEW/CANCEL are never interpreted as rollback or saved success.

Watch must connect to Desktop, implement the same contract/profile and limits,
require local unlock and batch approval, preserve parameters, reject duplicates
and atomically persist accounts plus receipts. Reconnect uses retained credentials
and fresh TLS; STATUS precedes explicit identical retry. Watch UNKNOWN does not
prove absence. See [session policy](session.md) and [lifecycle](lifecycle.md).
The common security standard and cryptographic parameters are unchanged; no
cross-repository AGENTS update is required by these Desktop changes.

## Verification

`tests/test_transfer_workflow.py` covers copied source → exact OFFER → parsed
receiver view → REVIEW → RESULT → cleanup with 1 and 50 accounts, empty/large
vault selection, malformed/incomplete/corrupted input, unsupported versions,
peer refusal and forged DTO metadata. It injects authenticated events; it does
not test TLS. Headless UI, protocol, lifecycle and native tests cover their own
layers. The existing production-CABI loopback harness is described in
[textual.md](textual.md); device acceptance remains separate. Run the repository
pytest/ruff/black/mypy commands and consult the [acceptance ledger](acceptance-ledger.md)
for native, installed-artifact and physical gates. Passing unit tests alone does
not establish cryptographic security or Watch integration readiness.


## Qt owner and real receiver simulator

`app.watch_transfer.WatchTransfer` owns the explicit selection, preview and code
widgets. `TransferWorker` owns a dedicated asyncio loop on a QThread and uses the
same `Transfer` backend as Textual. Interface enumeration also runs off the GUI
thread. Status signals contain only metadata; generation checks and sender
identity reject obsolete results. Code buffers are bounded, cleared and not
logged. Closing or locking clears visible/source data immediately, requests
backend shutdown and retains Qt owners until threads finish. External app-loop
exit joins workers before destroying the window. Network events never renew the
five-minute input inactivity policy, including the temporary source without a
vault. Temporary rows can be removed; closing their window clears the list.

The shared source moved to `transfer/source.py`; the old Textual module keeps
compatibility imports. Neither Qt nor the transfer backend imports Textual.

Developer-only gates (use an explicit trusted production artifact):

```powershell
.venv/Scripts/python.exe native/tools/verify.py --library build/t03-native-host/d2fa_transfer.dll --windows-pe
.venv/Scripts/python.exe native/tools/check_watch_simulator.py --library build/t03-native-host/d2fa_transfer.dll
.venv/Scripts/python.exe native/tools/check_qt.py --library build/t03-native-host/d2fa_transfer.dll
```

The first gate validates pinned source bytes and the exact production export
set. `--windows-pe` uses the build environment's pefile package to inspect x64
DLL exports without loading them or requiring Visual Studio. Existing dumpbin/nm
inspection remains the default for other developer gates. The GUI packager
reuses wheel artifact validation and includes the binary plus exact provenance
and license files under the installation's private `_native` directory.

`watch_simulator.py` is a small standalone peer accepting `--library`, `--port`
and `--scenario`. It connects only to loopback, uses the documented synthetic
pairing code `00123456`, and refuses to model storage for account names outside
`synthetic-*` with issuer `Synthetic`. It does not print accounts or persist
secrets. Use the gates above to supply synthetic sources and a loopback adapter;
the product UI does not gain a developer bypass or alternate DLL search path.
Do not send personal accounts to this tool.

Scenarios cover approval, refusal, locked vault, storage failure, unsupported
version, damaged frames, cancellation, lost RESULT with matching STATUS receipt,
and UNKNOWN followed by explicit identical retry. The in-memory receipt models
transaction decisions and counts commits; it does not prove Watch filesystem
durability or behavior after receiver process death. The 50-account case exercises a larger valid batch; separate framing/stream
tests cover partial I/O. Empty and invalid batches are refused before
network startup in unit tests.

The Qt native gate injects only trusted test library/interface providers. It
uses the actual Qt window, worker, LAN session, PAKE, full TLS, OFFER and receipts.
It also clicks Qt Cancel after OFFER delivery, checks simulated commit counts
for all outcomes, and repeats lost-result/retry/cancellation with a 50-account
temporary source. See the [local stabilization record](stabilization.md) for
executed checks and remaining shared-core/Watch/device requirements.
The packaged-payload gate can repeat those checks without importing application
code from the checkout or using installed site-packages:

```powershell
.venv/Scripts/python.exe scripts/gui_windows_smoke.py --payload build/transfer-qt-freeze/dist/Desktop2FA --report build/transfer-qt-freeze/smoke-report.json --transfer
```

For a Windows build with transfer, explicitly supply the reviewed native artifact:
`scripts/build_gui_windows.ps1 -NativeArtifact C:/path/to/production-artifact`.
It is a build input, never a runtime environment override. No source binary is
committed. Packaging changes here only make transfer dependencies available;
versions, installer configuration, publication and CI remain unchanged. The
production verifier still requires clean, unchanged committed sources. A dirty
local build is a functional test artifact, not a release candidate.

New transfer-specific Qt text currently follows the existing English fallback
when a catalog has no translation. Complete translation review remains a UX task
before presenting the feature as fully localized.

Without that explicit artifact the existing Windows build remains available,
but transfer fails closed when requested. An explicitly invalid artifact fails
the build; it never silently produces a non-transfer build. Existing CI calls
are preserved and no CI configuration was changed.
