# Experimental Textual configurator (T06)

Open **Watch transfer** or **Ctrl+T** in the existing Textual interface. This is
an unreleased configurator; normal installations without the private native
component can prepare sources/previews but cannot transmit. Compiler-free
distribution, shared-core/JNI corrections and physical paired acceptance remain
open. No transfer CLI or Desktop vault migration is introduced.

Choose a copied unlocked-vault source or a temporary memory-only source. Enter
on a table row toggles selection. Filtering uses the displayed preview and keeps
original identities; only 1–50 eligible, unique accounts can be previewed and
frozen. Seven-digit, missing-name and other unsupported legacy rows remain visible
and unchanged. Duplicate names/decoded keys are rejected as a batch; no row is
silently chosen or dropped. Algorithms, digits and periods are preserved.

Temporary entry accepts manual fields and explicit TOTP parameters, or a masked
provisioning URI. It never creates/saves a vault, journal or recovery file.
Selected temporary rows can be removed locally. Back retains the temporary list
only in app memory; Lock, input-idle lock, quit or restart clears it. A new
session freezes new IDs/bytes; in-session retry belongs to the same controller.

Previews render names literally. Unicode formatting characters appear as escapes
and literal backslashes are doubled, while original wire names stay unchanged.
Long ineligible legacy names explicitly mark preview truncation. No confirmation
view displays a secret or TOTP code. Source validation/preview allocate no wire
IDs; generation occurs only when freezing the selected transfer.

Select the LAN IPv4 explicitly; no default or VPN inference is made. Normal mode
advertises only the existing session metadata. Manual mode is a separate explicit
choice: enter the displayed Desktop IPv4:port **on Watch**. Discovery failure
does not silently fall back. Interface names are untrusted and escaped locally.

Explicit Start lazily loads only `transfer/_native/<platform-library-name>` from
the installation. Missing/invalid components produce a static error and leave
vault/TOTP use available. No user-supplied path, PATH/environment/development
directory, runtime compilation/download or alternate protocol is consulted.
This loader convention does not itself prove binary provenance or establish
supported distribution platforms; T07 must supply those artifacts and checks.

The controller enables masked pairing input only after bound PAKE_A, with its
absolute code-entry deadline. Leading zeros are retained, only ASCII grouping
spaces are removed, and exactly eight ASCII digits are required. Protocol,
native TLS, timeouts, receipt validation and STATUS-before-retry stay in transfer
modules rather than screens. Review never says saved; matching receipt metadata
shows added/skipped counts, and uncertainty explicitly says accounts may have
been added. CANCEL is not rollback. Source accounts/files stay intact; keep
service recovery codes. There is no restart recovery promise.

The screen/app owns cleanup across Back/Lock/quit and external/fatal shutdown.
The UI closes output and clears widgets/sources immediately, then joins owned
work. Old screen epochs, sessions and generations are ignored. It refuses a new
transfer while a previous one still cleans up. Transfer does not set global busy
or renew user activity; the original five-minute input idle applies even to a
temporary source at the root screen without a vault. Existing file-write busy
semantics are preserved. Python cannot forcibly stop native calls or guarantee
erasure of widget/event/runtime copies.

Headless scenarios use synthetic entries and an injected controller, not a
cryptographic/Watch peer. Existing real-CABI lifecycle gates separately cover
the backend. A separate production-CABI loopback tool composes the actual
Textual screen, both sources, masked code, native PAKE/full TLS and matching
synthetic OFFER/RESULT; it injects only the trusted test-library/interface
providers, never an authentication/controller substitute. Native CI exercises
this in a separate UI environment without changing the hash-pinned native test
environment. It still does not model Watch consent/storage.
[Selection/input captures](../../assets/screenshots/textual-ui/README.md)
also forbid native/network/vault I/O. Neither evidence proves the real Watch
receiver, consent, storage, compiler-free installation or device timing.
