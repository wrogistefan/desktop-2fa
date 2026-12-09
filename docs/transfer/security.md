# Transfer threat model and sensitive-data lifecycle

Design supplements [the current security model](../SECURITY.md) and
[Textual analysis](../textual-security.md). It does not change at-rest Argon2id,
AES-GCM, Desktop vault format, password rules or existing session policy.
v0.3 Sections 2–4 and 8–9 define the transport trust boundary.

The current SPAKE2/Edwards25519 and P-256 TLS profile is classical, not
post-quantum ready. Short-lived pairing codes do not protect recorded exchanges
against future quantum cryptanalysis. See the [PQ assessment](pq-transition.md)
for distinct confidentiality/authentication goals and the separate planned
profile; no cryptographic change or new security claim is introduced here.

Assets: selected account names/secrets, vault password/decrypted snapshot,
eight-digit code, SPAKE2 K, imported TLS credential, exact OFFER and trustworthy
save outcome. Assume trusted devices/build/toolchain and user control of both
screens. A LAN adversary may forge discovery, connect, modify/delay/replay/drop
traffic and cause denial of service. Malware, compromised OS, malicious IME,
screen observation and memory inspection remain outside protection.

| Threat | Required control and remaining limitation |
| --- | --- |
| Rogue mDNS/host label/interface | Treat metadata as untrusted; explicit LAN binding, PAKE + full verified TLS; no persistent device identity |
| Guessing or attempt confusion | Watch CSPRNG eight digits, one PAKE per code, three attempts per receive opening; one pending Desktop code input, bounded deadlines; eight digits do not have 128-bit entropy |
| Premature secret release/downgrade | Native-only exact SPAKE2/importer/TLS profile; no application data before Finished/profile checks; no certificates, weak fallback, 0-RTT/tickets/resumption |
| Replay/cross-session mixing | Exact roles/sid/wid/context, single owner/channel/batch, frozen bytes and digest; new authenticated TLS on reconnect |
| Memory/CPU exhaustion | Bound preflight/application frames before allocation, JSON depth, source/count/label limits, queues, pending connections and complete-frame/write deadlines |
| False success or duplicate save | Verify result partition/IDs/digest; STATUS before retry, same OFFER; Watch encrypted atomic receipts and duplicate rules; UNKNOWN is not proof of absence |
| Stale approval or local lock | Watch exact candidate approval and recheck under mutex; Desktop generation ownership and lock teardown; traffic never renews inactivity |
| Cancel racing with commit | No rollback promise past Watch boundary; TOO_LATE followed by actual RESULT when available; missing acknowledgement is unknown |
| Secret leakage via tooling | Static errors, redacted repr, no frame tracing, TLS keylog callback, crash locals, diagnostics upload or plaintext journals |

No TLS key logging may honor `SSLKEYLOGFILE`. Test the environment variable with
a temporary synthetic path and require no output file. Logs, exceptions, screen
captures, subprocess arguments and environment must contain no code, password,
secret, K/PSK, URI or decrypted OFFER. Account names are also withheld before
authentication. Do not make remote calls to external services as part of runtime
transfer, open UPnP mappings or fall back to phone/LTE.

## Ownership and cleanup

| Data | Owner / lifetime / cleanup |
| --- | --- |
| Vault password | Existing unlock worker only; never passed to transfer, stored in controller or sent to Watch |
| Source snapshot | Existing unlocked vault or temporary UI source; transfer holds only selected copied records; source vault stays unchanged |
| Code | Masked field until submission, bounded pending attempt; clear widget/queued references on submit, failure, cancel or timeout; never store numeric form |
| PAKE context/K | Native single-use context; free PAKE after processing/error and clear controlled K buffers after importer use; never expose production K to Python |
| Imported credential | Native owner in RAM, authenticated reconnect only, maximum original 15-minute session; terminal close destroys it |
| Exact OFFER/IDs/digest | Controller RAM for one immutable batch until terminal session cleanup; retain bytes for retries, never write a file/receipt/clipboard |
| UI events/labels | Minimal phase/result metadata; literal rendering; clear forms/history on lock/teardown, discard old generations |

After success explicitly end the session (STATUS may be used until then). On
cancelled/expired/failed sessions close tasks/channels/listener/advertisement and
native handle, release source/OFFER/code references and clear controlled mutable
buffers. Test cleanup under native exceptions, worker cancellation and late
callbacks. Do not let a widget's repr or a chained parser/native exception embed
input. No sidecar cache or restart recovery is introduced.

Python, CFFI, Textual, native libraries and the OS may copy data. Clearing buffers
does not guarantee erasure from RAM, swap, hibernation, terminal capture or crash
dumps. Masking cannot guarantee desktop screenshot blocking or prevent an IME
from learning input. These limitations must remain visible in user guidance.

Watch activation remains local: each new vault session needs manual password,
separate v2 migration consent when needed, then batch approval. Never restore
Remember/cache unlock, remotely request migration, extend its 60-second idle
policy with network traffic, or assume screen locking can undo a started save.
Pending Watch UI/network/lifecycle integration and wrapper/profile security
review block real-secret acceptance independently of Desktop CI.

## Desktop validation and errors

The configurator displays fixed, actionable messages for invalid selections,
unsupported versions and validated Watch refusals. It preserves the separate
saved/not-saved/unknown outcome: even a storage or protocol error cannot prove
rollback. Directly constructed DTO metadata is not authoritative; receipt
matching reparses the exact OFFER bytes. See the
[developer guide](developer-guide.md) for object ownership and versioning.


## Qt composition

The Qt configurator uses the same codec, native authentication and session
policy as Textual. It does not implement a second protocol or weaken native
library loading. Its worker owns the asyncio loop, code future and session;
only bounded controls and fixed, secret-free observations cross the Qt boundary.
Lock/close drops source/widget references immediately and requests withdrawal;
Qt owners survive until cleanup joins. Application event-loop exit also joins
workers. No forced thread termination or guaranteed Python memory erasure is
claimed. Five-minute user-input inactivity applies to the temporary source too.

Synthetic receiver tools connect only to loopback and use explicit synthetic
accounts. They retain receipts only in process memory, so their successful
commit/retry tests are not evidence of Watch durable storage, local consent or
Android lifecycle behavior. They reuse the real pinned C ABI/profile rather
than substitute plaintext or a weaker TLS implementation.
