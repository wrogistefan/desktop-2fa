# Security Model

For the historical 1.1.0 dependency findings and published 1.1.1 patch, see
the [release record](release-1.1.md). The patch updates the affected dependency;
Store certification itself does not resolve dependency findings. No confirmed
application exploit path or blanket non-applicability is claimed.

## MSIX deployment boundary

The [MSIX Store channel](msix-release.md) packages the existing full-trust
desktop runtime. It is not an AppContainer sandbox and does not protect decrypted
secrets against malware running as the same user. The Store signs distributed
packages after certification; checksums and local build provenance do not certify
the application or vault implementation.

The package installation directory is read-only. Vault paths and cryptographic
format remain unchanged; keep encrypted backups outside package-private storage.
MSIX uninstall/reset may remove private preferences or files deliberately placed
inside package-managed storage. Store updates do not acquire the Inno installer
mutex and may terminate processes; installed update/interruption and coexistence
acceptance remain mandatory release gates. Build scripts do not install packages,
modify certificate trust or discover/migrate user vaults.

## Windows installer boundary

The [Windows installer](windows-installer.md) installs a manifest-checked GUI
payload for the current user without elevation or network downloads. Hashes
detect differences from trusted local build inputs; they do not authenticate an
unknown manifest or defend against a compromised build host. Initial installer
artifacts are unsigned. A clean-host run without SmartScreen warnings does not
guarantee that other hosts will accept the same artifact without warnings.

The per-user program directory is writable by that user. The installer does not
protect against malware already running as the same user. It never discovers,
migrates or deletes vaults/preferences and does not change encryption or file
formats. Uninstall removes recorded installed files, without wildcard cleanup of
unknown files. GUI startup and installer operations register per-user Windows
kernel markers before checking the opposite marker. The installer holds its
marker through exit, preventing a new guarded GUI session while files change;
an active GUI marker prevents installation/removal. Native API errors fail closed.
The profile identity is derived from the Windows Local AppData path without
storing it in marker names. No WMI or network lookup is used. This coordinates
cooperating current binaries; pre-release r3 binaries lack the protocol and must
be closed manually. It does not prevent deliberate interference by local malware
or guarantee that native bootloader file access never races with removal.

The planned [local device-to-device transfer](transfer/README.md) has a separate
[threat model](transfer/security.md) and acceptance gates. It requires no Internet,
cloud or relay, and is not implemented in 0.11.0. It does not change the existing
vault protection or permit real-secret reception based on host CI alone.

Experimental [host-wheel assembly](transfer/distribution.md) verifies the private
production artifact file set, source manifest, exact exports and license pins.
The artifact is trusted build input; these checks do not authenticate arbitrary
binaries or a compromised build/installation. Installed gates test native and
OpenSSL coexistence outside checkout. No release or paired acceptance follows
from a passing host gate, and ordinary builds still omit native components.

This document summarizes the security properties and limitations of the
currently implemented Desktop-2FA application. It is not an independent audit,
certification, or guarantee that every deployment is secure.

Atomic publication and crash durability are separate guarantees. POSIX writers
sync the parent directory after publication; Windows has no added directory
sync. A post-publication error does not mean rollback. See
[persistence evidence and platform limits](persistence.md).

## What the application does

- Stores TOTP entries in a local encrypted vault; there is no cloud vault or
  server-side password verifier.
- Experimental external adapters parse selected plaintext files locally and
  validate their TOTP outputs. They are not wired into CLI import, do not decrypt
  foreign encrypted backups, and abort on malformed/unsupported OTP records.
  Their error messages exclude export contents. See [adapter limits](import_adapters.md).
- Accepts only encrypted payload schema 1. Unknown schema versions and unknown
  vault/entry fields are refused before mutation or re-save, preventing silent
  metadata loss. Refusal does not alter the original file; no automatic format
  downgrade, metadata stripping or recovery is attempted.
- Derives a 32-byte key using Argon2id (time cost 4, memory cost 128 MiB,
  parallelism 2, 16-byte salt) and encrypts vault data using AES-256-GCM
  (12-byte random nonce and 16-byte authentication tag).
- Uses `.d2fa` for new default filenames and generated backups; the suffix is
  not a security or format check. Legacy explicit filenames remain supported.
  If both default names exist, CLI/Textual require an explicit path rather than
  silently selecting a different vault. No automatic rename or migration occurs.
- Accepts regular vault files up to 10 MiB. Saves are written to a temporary
  file and then replace the selected vault path.
- Requires a password when a CLI operation loads an existing vault. The
  `d2fa vault unlock` command checks the password and reports success; it does
  not create a persistent unlocked session or bypass password entry for later
  commands.

For the exact binary layout, see [crypto.md](./crypto.md).

## Threat model

### Protection provided

If an attacker obtains only a copy of the encrypted vault, AES-GCM protects its
contents from direct reading and detects changes to the encrypted payload.
Argon2id increases the cost of each offline password guess. The random salt
prevents precomputed password tables from being reused directly across vaults.

These controls depend on the user's password, the cryptographic libraries, and
the integrity of the machine on which the application runs. They do not make
weak passwords unguessable or eliminate the risk of offline guessing.

### Not protected against

- Malware, a compromised operating system, keyloggers, or an attacker with
  access to the machine while the vault is open.
- Theft of a password from command-line arguments, a password file, shell
  history, process inspection, or other system tooling. Prefer the interactive
  prompt where available; protect password files with operating-system
  permissions.
- Recovery of passwords or erasure of secrets from Python process memory.
- Clipboard history or other software that observes copied TOTP codes.
- Rollback to an older valid vault file. There is no freshness or
  anti-rollback mechanism.
- Online rate limiting: password checks are local, and the application does
  not impose a failed-attempt lockout.
- Automatic migration of vaults without the current versioned header.

## Password handling

Password-strength diagnostics use fixed messages. Evaluator scores and feedback
are not rendered, so unexpected password-derived text cannot enter diagnostics.
The weak/strong decision is still visible; this does not protect passwords from
process inspection or guarantee erasure from Python memory.

The CLI rejects empty passwords. For interactive creation and password
changes, it evaluates the proposed password with `zxcvbn` and treats scores
below 3 as weak. By default, a weak password triggers a warning and
confirmation; setting `security.reject_weak_passwords = true` in
`~/.config/d2fa/config.toml` rejects it instead.

This strength check is limited to the interactive new-password flow.
Passwords provided through `--password` or `--password-file` are not checked
by the creation/change enforcement flow. However, if
`security.warn_on_weak_existing_passwords = true`, `d2fa vault unlock` also
evaluates the existing password and warns when its zxcvbn score is below 3,
including passwords supplied with those options. The score estimates
guessability; it is not an entropy guarantee or proof that a password will
resist attack. The `--allow-weak-passwords` flag and
`D2FA_ALLOW_WEAK_PASSWORDS=1` environment variable bypass the interactive
creation/change strength check.

The public `Vault.save()` and `Vault.load()` API require an explicit, non-empty
password. Omitting the argument raises `TypeError`; passing an empty string
raises `ValueError`. Earlier versions allowed the API to create vaults with an
empty password. Such vaults must be opened and re-saved with a non-empty
password using the previous release before upgrading; the current API will not
open them.

Password files use strict UTF-8 without BOM and remove exactly one optional
final LF or CRLF. Other spaces, tabs and Unicode are significant. Empty or
malformed files fail before decryption; diagnostic messages omit file contents.
The file reader never retries a stripped, differently decoded or normalized
password after failed authentication, and the selected vault is not rewritten.
Old files read through locale-dependent `.strip()` may need explicit correction
to represent the actual previous password; see the
[compatibility procedure](./user_manual.md#password-file-format-and-compatibility).
The KDF, encrypted format and existing strength-check scope are unchanged.

The password is not stored in the vault. `d2fa vault unlock` only verifies it
for that command; later commands still need a password or interactive prompt.
Avoid `--password` where command-line arguments may be visible to other users
or recorded by tooling.

## TOTP secret entry

Interactive `add` requests its dedicated secret with hidden input, reducing
exposure through normal terminal echo and scrollback. Name and issuer prompts
remain visible. Add success/validation messages omit the key and the complete
provisioning URI. CLI URI errors use a fixed message, since parser exceptions
may contain input. This does not change validation, stored key bytes, encryption
or TOTP parameters.

Positional secret and URI arguments are still supported and may be exposed by
shell history, process inspection or recordings. A URI pasted at the visible
issuer prompt can also be echoed in full. Use a plain issuer plus the dedicated
hidden secret prompt when avoiding these input exposures. Hidden entry does not
protect against keyloggers, a compromised host or process-memory inspection.

## TOTP input and entry selection

TOTP creation and generation reject invalid Base32 and empty decoded keys.
New-input normalization changes only case, ASCII spaces and Base32 padding,
preserving the decoded key bytes; it never folds Unicode into key material.
Stored models retain legacy empty strings and historically admitted
Unicode-folded strings unchanged so the vault can still be listed and valid
entries used. Generation refuses these invalid entries with an explicit error;
no code is computed or copied from an empty or Unicode-folded key. Repair
requires valid provisioning data from the original provider, not a guessed or
automatically substituted key. See the [user manual](./user_manual.md#legacy-invalid-totp-secrets).

Rename resolves an exact account name before an issuer fallback and refuses
ambiguous names without an explicit selector. It checks destination uniqueness
before changing account name or issuer. Legacy duplicates can be repaired with
the one-based numbers from `list --indices` and `rename OLD NEW --index N`;
the chosen entry must match the old name at the selected lookup tier. Secret
bytes and TOTP parameters are preserved without a format migration.

These indices describe current list positions, not persistent identifiers.
They do not protect against concurrent edits between listing and renaming;
avoid concurrent changes and refresh the list after additions or removals.

## Files and backups

Expected CLI failures are classified by exception type and return non-zero
status without printing raw exception data that may contain secrets. Failed
authentication is never treated as a request to initialize an empty vault;
a detected vault that cannot be loaded is not replaced with an empty one.
CLI helper failures propagate a non-zero status instead of a success sentinel.
This improves automation's ability to detect a failed operation; it does not
add concurrency or filesystem durability guarantees.

The application rejects non-regular vault paths and files larger than 10 MiB.
Before saving, it validates the serialized data using the loader's model and
checks the exact output size, including the 49-byte D2FA v1 overhead. Invalid
mutations (such as a zero TOTP period) and oversized output are rejected before
filesystem changes, preserving the previous file. This protects against saving
data the loader would reject; it adds no concurrency or crash-durability guarantee.
When saving, it writes a unique temporary file in the destination directory,
flushes the file, and replaces the destination. This reduces the chance of a
partially written vault but does not protect against filesystem failure,
malicious replacement, or rollback to an older copy.

Encrypted export is create-only by default. Publication uses a hard link to
the fully written temporary file in the destination directory, so a competing
process that creates the destination first keeps its file. Existing targets
cause refusal (CLI status 6); hard-link support is required and failures do
not trigger a replacement fallback. `export --force` explicitly authorizes
replacement of a distinct destination. Source identity is checked using file
identity (covering hard links and path aliases), and destination symbolic links,
including dangling links, are refused even with `--force`. Ordinary vault saves
continue replacing their selected file.

These checks protect against accidental overwrites and competing destination
creation. They do not lock the source or protect against an attacker replacing
path components or file identities during export. Use directories controlled
by the user. Export adds no power-loss guarantee. Temporary-name cleanup is
best effort; an unlink failure can leave
an additional encrypted copy. Export uses fresh salt and nonce, so its bytes
need not match the source even though the contents and password are retained.

For read-modify-write updates, the loaded encrypted snapshot is hashed in
memory. Publication takes a short nonblocking OS lock, checks that the snapshot
is still current, then replaces the file. A stale writer fails explicitly,
including after a password change. Initial CLI creation and backup publication
are create-only. Tests reproduced two successful stale writers losing an
addition before this guard; synchronized regression processes now require an
explicit conflict. This is regression evidence, not an independent audit.

The persistent `.NAME.lock` sidecar contains no vault data or password. Its
inode must remain stable; never remove it while writers may be active. Locks
are released by closing the descriptor, including process exit. A busy lock
fails immediately (status 6) without waiting or retrying a password. File
symlinks and multiply linked targets are refused for writes; directory aliases
share the canonical lock. POSIX uses `flock`; Windows locks one byte with
`msvcrt.locking`. Validate network/removable filesystem lock semantics before
relying on them; these tests cover local CI filesystems only.

The guard coordinates writers running this implementation. Older versions,
external tools, forced full replacements and hostile directory changes are
outside the optimistic mutation contract. A fresh `Vault` has no loaded
revision and remains an explicit replacement API; mutation callers must load
the existing destination. This adds neither rollback protection nor crash
durability guarantees. The file format and cryptography are unchanged.

The `d2fa backup` command loads and decrypts the source vault, then saves a
separately encrypted backup using the same password. A backup therefore
contains the same secrets and should be protected like the original. Keep
backups in a location protected by operating-system permissions and, where
appropriate, full-disk encryption. Test recovery before relying on a backup.

The application does not explicitly set vault or directory permissions in a
portable way. Review and configure access permissions using the facilities of
your operating system. On Unix-like systems, restrict the vault directory and
file to the account that needs access.

## Cryptographic details

The current vault format has a `D2FA` magic value, one-byte format version
(`0x01`), a 16-byte salt, and an AES-GCM blob containing a 12-byte nonce,
ciphertext, and 16-byte tag. The key derivation and encryption parameters are
described in [crypto.md](./crypto.md).

AES-GCM authentication failures (including wrong passwords and modified
encrypted payloads) raise `InvalidPassword`. `CorruptedVault` is raised only
when decryption succeeds but JSON or vault-model validation fails.

The format does not use AES-GCM associated data for the header. The parser
checks the magic and version, while the salt is used to derive the key. There
is no separate authenticated-header mechanism, rollback protection, key
ratchet, or forward secrecy.

Cryptographic operations use `argon2-cffi` and `cryptography`; randomness is
obtained through Python's `os.urandom()`. Derivation time depends on the
hardware and system load. This documentation makes no fixed timing or
password-cracking cost claims.

## Standards references

The implementation uses algorithms specified by RFC 9106 (Argon2), NIST
SP 800-38D (GCM), FIPS 197 (AES), and RFC 6238 (TOTP). These references
describe standards; they do not imply that Desktop-2FA has been independently
audited, validated, or certified as compliant.

## Security reporting

Report suspected security vulnerabilities privately to
[security@desktop-2fa.org](mailto:security@desktop-2fa.org). Do not open a
public issue or include real vault files, passwords, or TOTP secrets in a
report. For general questions and support, contact
[contact@desktop-2fa.org](mailto:contact@desktop-2fa.org).

---

This document covers the unchanged storage model, retained Textual behavior and
the 1.0.0 desktop application below. Review the source and installed version for
a particular release. Validation and publication evidence are tracked in the
[v1.0 checklist](release-v1.0.md).

## Desktop GUI (1.0.0)

The account list generates codes through the unchanged TOTP engine and
does not write vault data. Explicit Copy uses a worker. Locking clears displayed
rows and invalidates pending UI callbacks, but cannot undo a clipboard call
already in progress or erase Windows clipboard history. See the [account-list
behavior and memory limits](design/gui-accounts.md#clipboard-and-memory-limits).

The desktop GUI uses the existing Vault API with
background work, masked/cleared password fields, manual/five-minute idle locking
and deferred close. Account writes authenticate again and check the displayed
encrypted revision. QR images are decoded offline with explicit confirmation;
backup export and restore write new encrypted files and refuse occupied targets.
See [GUI vault security](gui-vault-security.md),
[QR handling](design/gui-qr-import.md) and
[backup/restore boundaries](design/gui-backup-restore.md).

The per-user Windows installer does not migrate or remove vaults/preferences.
Native markers coordinate application startup and installer operations; they
do not authenticate a downloaded installer or protect against a compromised
Windows account. The 1.0.0 Windows installer is unsigned. CLI/Textual sessions, vault format
and cryptographic parameters are unchanged; no migration is introduced.

## Textual session (0.11.0)

The terminal interface now supports account/vault operations with per-operation
password authentication, a decrypted in-memory session, manual locking and
automatic locking after five minutes without keyboard/mouse/paste input.
The application retains the decrypted `Vault` in `self.vault` between UI
operations while unlocked. Locking or exit releases that session; neither
guarantees erasure of Python/system memory copies. This differs from separate
CLI processes: `vault unlock` does not authenticate subsequent CLI commands.
Masked inputs and sanitized error boundaries reduce accidental disclosure; they
do not guarantee erasure of Python objects or queued input messages. Worker
operations retain the existing vault revision and publication guards, including
post-publication uncertainty. No file format, crypto parameter, networking or
migration change is introduced. See the [UI threat analysis](textual-security.md)
and [user guide](user_manual.md#textual-terminal-ui).

## Experimental transfer adapter boundary

The [CFFI owner](../native/adapter.md) accepts only an explicitly selected trusted
native library. It gates application bytes on full native TLS authentication,
serializes handle ownership and clears controlled temporary buffers. This is not
guaranteed Python memory erasure or a binary authenticity check. Session deadlines
and Lock/cancellation enforcement remain required integration work; the adapter
is not enabled by ordinary CLI/Textual startup. Shared-core reconnect/JNI review
gates remain open before T03 acceptance or any use with real secrets.

The [pure session policy](transfer/session.md) preserves uncertainty after a
possible OFFER write, requires matching RESULT before success, and uses STATUS
before explicit identical retry. It does not authenticate channels or replace
transport deadlines, native cleanup or Textual inactivity enforcement.

The [initial authentication owner](transfer/pairing.md) enables its code callback
only after bound PAKE_A, runs native operations sequentially in workers and
returns only after full native TLS/profile authentication. Cancellation closes
the socket immediately and joins in-flight native work before handle cleanup;
Python cannot forcibly stop a blocked native call. This initial-attempt layer
does not send accounts or implement RESUME/application orchestration.

The [authenticated frame stream](transfer/stream.md) preserves exact outgoing
payloads, bounds framing and backpressure, and retains pending native-write
buffers across WANT without allowing application reads to replace them. It
closes the socket on fatal failure/cancellation; the controller must additionally
join operations and disconnect or close the native owner. Only a matching
session receipt can establish saved outcome; successful TLS/write is insufficient.

The [incoming RESUME owner](transfer/resume.md) validates the original participant
before moving a retained credential and runs fresh full native TLS without PAKE.
The controller must enforce original lifetime/attempt policy and HELLO/STATUS
ordering; an accepted failed handshake destroys the transferred native context.
Cancellation/expiry end retained ownership. Known shared-core/JNI gates remain
open; the synthetic abrupt-disconnect test does not prove close-notify recovery.

The [explicit LAN session owner](transfer/lifecycle.md) composes opt-in selected-
IPv4 networking, discovery/manual mode, full initial/RESUME authentication and
conversation ownership. Late resources returned during cancellation are registered
before joined cleanup; local end/lock closes sockets and starts advertisement
withdrawal independently of native worker completion. Original/review deadlines
survive setup and OFFLINE. The [Textual configurator](transfer/textual.md) adds
explicit source/interface selection and input-idle cleanup; shared-core/JNI
acceptance gaps remain unresolved. It loads only the installation's private
native path on explicit start, never a development/PATH/environment fallback.

The [serialized conversation](transfer/conversation.md) applies session effects
through bounded queues and a single event owner. Heartbeat ticks and complete
frame deadlines are distinct. Lock closes output before joining work; transport
loss retains credentials only after successful native disconnect, and fatal
classification survives concurrent shutdown. The outer LAN owner composes this
actor; the Textual configurator supplies app ownership and input-idle cleanup.
Network traffic does not renew user inactivity.

The [opt-in TCP foundation](transfer/transport.md) binds only an explicitly
selected IPv4, reserves one participant and bounds preflight/native chunks and
I/O deadlines. It is not an authentication layer; no transfer UI or startup
listener is enabled. The [discovery foundation](transfer/discovery.md) enumerates
OS IPv4 candidates without choosing a default or inferring LAN trust from IP
ranges. Its opt-in mDNS advertisement uses one explicit interface and public
session metadata only; discovery does not authenticate a peer. Cancellation
joins advertisement cleanup, with bounded goodbye and emergency socket closure.
The LAN owner and experimental Textual configurator compose these foundations;
paired acceptance and compiler-free distribution remain pending.


## Qt Watch transfer

The local [native lifecycle import](transfer/native-lifecycle-update.md) retains
transfer credentials after authenticated close_notify only when the native
disconnect operation succeeds. Fresh full TLS and the original session limits
are still required. Fatal record/authentication failures destroy the context;
no new wire profile, vault migration or PQ security claim is introduced.

Repository builds include opt-in Qt transfer of selected TOTP accounts over the
same authenticated LAN backend as Textual. This operation never exports the
Desktop vault password or encrypted vault file. See the [transfer threat
model](transfer/security.md) for native authentication, discovery metadata,
outcome uncertainty, worker ownership and cleanup boundaries. Five-minute
input-idle lock covers the temporary source without a vault too. Product
operation needs the installation's private native component; no runtime DLL
search, download, insecure fallback or automatic network listener is added.
Physical Watch acceptance and independent native composition review remain
separate from synthetic Desktop tests.
