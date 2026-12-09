# Experimental Python owner (T03)

`desktop_2fa.transfer.native` is an explicit, UI-independent ABI-mode CFFI
adapter. Normal CLI/Textual startup does not import CFFI or load a binary.
The optional `transfer` extra declares CFFI; installing it does not supply a
native binary or enable networking. End-user packaging remains T07.

Developer use requires a trusted, verified absolute library path. Never accept
this path from a peer. Loading native code executes it; the adapter is not a
binary signature verifier or sandbox. Missing CFFI/library/symbols fail with a
static `NativeError`, without trying system search paths, compilation, downloads
or an alternative TLS/PAKE implementation. There is no production key accessor.

`NativeLibrary.desktop(sid, wid, code)` accepts raw 16-byte IDs and a mutable
eight-digit ASCII code, preserving leading zeros. It overwrites the supplied
code buffer and its native temporary copy. This is limited lifetime management,
not a guarantee that Python/FFI/runtime memory has been securely erased.
Use the returned channel as a context manager; the caller must close it on
cancellation, timeout, Lock and all terminal paths. No destructor substitutes
for explicit ownership. Calls are serialized per owner; the shared core also
serializes its ABI. UI callers must use workers, never block the event loop.

The owner enforces PAKE → credential → TLS handshake → authenticated application
I/O. PAKE finish alone never permits read/write. Only native `tls_step == 1`
(including native TLS profile checks) authenticates. Invalid local inputs/states
are rejected before calling C; a native failure or invalid result closes the
handle. Close is idempotent. The owner retains the loaded library while alive.

Feed/drain/read/write chunks are at most 16384 bytes. Empty read/drain means
more I/O is needed, not socket EOF. A zero write result retains the identical
native pointer, length and plaintext for `retry_write()`. New writes and reads
are rejected until it completes; output may be drained and ciphertext fed.
Positive writes must consume the full chunk (the shared core does not enable
partial writes). Completion/disconnect/close clears the controlled pending copy.
Socket backpressure and cancellation must not silently discard a pending write.

`disconnect()` after authentication discards TLS while retaining the credential;
`start_tls()` then requires another full handshake before application I/O.
With the coordinated Watch lifecycle pin, a `-1` authenticated read/write result
is recoverable only if native disconnect succeeds. `NativeDisconnected` (a
`NativeError` subclass) then reports channel loss; no application I/O is allowed
until fresh full TLS. The controller's subsequent disconnect is idempotent.
Native fatal errors/FFI exceptions remain terminal. See the [import and threat
analysis](../docs/transfer/native-lifecycle-update.md).
Session lifetime, code expiry, review/idle deadlines and reconnect limits remain
the T04/T05 caller's responsibility, including while disconnected. The owner
does not create a socket, listen, advertise, select accounts or write a vault.

## Synthetic verification and limits

`tests/test_transfer_native.py` uses C-ABI doubles to verify state gates, code
cleanup, exact pending-buffer reuse, bounds, terminal failures and cancellation.
It is not cryptographic evidence. Run the real adapter gate with a T02 binary:

```powershell
.venv/Scripts/python.exe native/tools/check_adapter.py --library build/t03-native-host/d2fa_transfer.dll --count 1000
```

Without `--jar`, Alice uses the same C ABI in-process; this is not JNI evidence.
With `--jar` and `--watch-source`, it uses the pinned Watch host PoC over private
child pipes. CI compares pinned source blobs before building, then builds JDK17
Kotlin/JNI and performs 1000 exchanges on each host. Each exchange transfers
only a synthetic marker in both directions and repeats full TLS after disconnect.
The first fragments ciphertext one byte at a time. Separate wrong-code,
wrong-context and wrong-role cases must fail authentication. `SSLKEYLOGFILE`
points at a synthetic temporary path and must remain absent. Only static gate
status is printed; no key, PIN, packet or native exception text is logged.

Local Windows evidence: the downloaded non-test artifact from T02 run
46110981315 passed 1000 in-process CFFI exchanges, reconnect, negative cases and
keylog guard. This does not establish Kotlin/JNI or other-platform results.
Record CI results separately; do not close T03 based on this partial evidence.

The subsequent [local lifecycle import](../docs/transfer/native-lifecycle-update.md)
includes the committed Watch fixes for authenticated `close_notify`, stable JNI
pending-write storage and the product disconnect declaration. Its separate CFFI
gate injects `close_notify` and a damaged authenticated record; this adapter gate
does not force JNI WANT_WRITE or allocation failures. Fresh JNI, physical-device,
packaging and complete adversarial acceptance remain open. The owner's Watch
worktree is read-only during Desktop stabilization.

The partial forbidden-TLS host gate uses a production-export library:

```powershell
.venv/Scripts/python.exe native/tools/check_tls_rejection.py --library build/t03-native-host/d2fa_transfer.dll --count 10
```

After valid synthetic PAKE, ordinary TLS 1.2 and TLS 1.3 clients offer the correct
ALPN but no imported PSK. Desktop must fail terminally and clear its handle;
peer-side errors alone do not count. Successful native control exchanges bracket
each pair. This does not test correct-PSK peers with forbidden groups, ALPN,
PSK-only exchange, resumption or early data. The command above is a Windows usage
example, not a claim that the existing DLL contains the newly imported source.
