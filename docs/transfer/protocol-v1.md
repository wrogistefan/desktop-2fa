# Desktop strict protocol foundations (T01)

Implemented under `desktop_2fa.transfer.protocol`, independent of Textual, CLI,
sockets, native libraries and vault file access. No listener or transfer action
is enabled. Use only the [v0.3 contract](desktop-2fa-transfer-v0.3.md); this note
describes implementation boundaries, not a replacement wire specification.

- `codec`: bounded strict UTF-8/JSON, nesting checked before recursive decoding,
  duplicate/escaped duplicate keys rejected, integer syntax only, exact fields,
  account validation and immutable exact-byte `Offer`. Snapshot bytes before
  parsing/hashing; SHA-256 excludes the length prefix. No JSON canonicalization
  is needed for retries. `Account`/`Offer` repr excludes names and secrets.
- `messages`: preflight and post-authentication directional schemas. PAKE Base64
  must round-trip to exactly 32 bytes. `Message.data()` gives an owned copy;
  repr contains only its validated type. `match_receipt` checks transfer/digest,
  a complete disjoint item-ID partition, accepting either list order.
  Matching REVIEW still does not establish a save. These parsers do not prove
  TLS or enforce session ordering: future owners must supply both.
- `framing`: four-byte unsigned big-endian lengths; 1..2048 preflight or
  1..262144 application bytes, before payload allocation. Injected exact reads
  request only missing bytes, preserve subsequent TLS/frame data and use one
  absolute complete-frame deadline. The I/O provider must actually enforce
  read timeout; an independent socket write watchdog is still required. A
  blocking callback cannot be interrupted by this pure helper.
- `source`: `build_offer` accepts an explicit selected sequence of `TotpEntry`
  objects and freezes copied account data. No password, path, file read/write or
  source mutation. It validates all selected positions and reports ineligible
  positions through a static `SelectionError`. Positions refer to the supplied
  selection; a future UI must map them to explicit original rows. Its `issues`
  tuple preserves each position's category, including unsupported TOTP.

Eligible source keys may contain the ASCII spacing/case/padding accepted by the
existing Desktop decoder. Only the outgoing copy becomes canonical unpadded
uppercase Base32, with a round-trip check that rejects noncanonical trailing
bits. Null names, seven digits, unsupported periods, oversized values and other
wire-ineligible historical entries remain valid for their existing local uses;
the transfer builder rejects them without changing the storage schema. It also
rejects repeated decoded keys or exact name pairs within the outgoing batch.
Watch's raw OFFER parser checks duplicate item IDs; duplicate secret/name
planning remains a separate Watch validation stage. The Desktop parser mirrors
that division so its shared vectors retain the same semantics.

CSPRNG transfer/item IDs are generated only after eligibility/duplicate checks.
Item-ID collisions retry with a bounded attempt count; RNG failure or repeated
collisions produce a fixed local error rather than a loop or duplicate IDs.
Retry must retain the returned `Offer.payload`; rebuilding the selection creates
new IDs/bytes and is not a retry. No receipt journal or restart recovery exists.
Holding immutable strings/bytes is not guaranteed RAM erasure; the future
controller must release them at terminal cleanup as specified in
[the memory lifecycle](security.md).

Errors expose only `ErrorCode`, validated item IDs or selected positions. Parser
and I/O exceptions are discarded before creating the outward error, without
retaining a secret-bearing exception context. Do not log raw decoded dictionaries,
`to_wire()` values, payload bytes or exceptions with captured locals. Outgoing
encoding checks exact escaped UTF-8 size, nesting and scalar types before JSON
materialization. Source names are length-checked before encoding, and source
key formatting is capped at 262144 characters before normalization/decoding;
oversized historical source data remains unchanged and ineligible. No API here
authorizes sending application bytes before full TLS.

The [pinned shared fixture manifest](../../tests/fixtures/transfer/README.md)
records hashes and provenance. Tests cover shared vectors, malformed/oversized
inputs, lexical depth, exact encoding, source preservation, partition checks,
fragmentation/coalescing, truncation and controlled complete-frame time. These
are pure synthetic checks, not native authentication or a paired transfer.
The existing Vault API/exceptions, CLI paths/exit codes, cryptography, storage
versions and immutable historical vault fixtures are unchanged; no migration
or data-recovery procedure is needed for this internal foundation.

## Local checkpoint and remaining evidence

On Windows with the existing repository environment:

- `.venv/Scripts/python.exe -m pytest -q -p no:cacheprovider tests/test_transfer_protocol.py`:
  139 passed, including all 24 pinned Watch vectors.
- `.venv/Scripts/python.exe -m ruff check .`: PASS.
- `.venv/Scripts/python.exe -m black --check .`: PASS (88 files).
- `.venv/Scripts/python.exe -m mypy src`: PASS (42 source files).
- Local documentation targets and `git diff --check`: PASS.

The first lint run found one unused test import, removed before these passing
checks. Full pytest is running separately at this checkpoint; its result and
final-head CI/reviews must be recorded on the PR before merge. Cacheprovider is
disabled only to avoid the sandbox's cache-directory write warning; test
selection is unchanged. No Watch/native/device/network execution is claimed.
These checks establish neither transport authentication nor complete transfer
readiness. The parent roadmap stays open for the other implementation and final
acceptance gates.

## Review follow-up

The pre-review head `951ad2c` passed the full local command
`.venv/Scripts/python.exe -m pytest -q -p no:cacheprovider`: **1241 passed,
7 skipped**, one existing zxcvbn deprecation warning (565.35s). This is not a
full run of subsequent edits. Review fixes passed **155 focused tests**, Ruff
and mypy; final-head full CI must pass before merge.

Verified review findings added constant Message repr, pre-allocation outgoing
size/source bounds, per-position eligibility categories and bounded ID collision
retry. Receipt list order is not a v0.3 wire condition and is now accepted in
either order. START already checked its profile through the common non-PAKE
branch; explicit wrong-profile tests cover all four profile-bearing messages.
The shared Cc/U+202D/U+202E name rule remains unchanged. Broader bidi controls
require an unambiguous escaped local display in T06; broadening wire rejection
without an approved contract update is not part of this fix.
