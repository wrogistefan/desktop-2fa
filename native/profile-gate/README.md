# Correct-PSK TLS profile gate

Developer-only synthetic hostile Alice, paired with the production Desktop/Bob
C ABI. This is separate from the byte-identical imported `native/transfer/`
sources. It uses the same pinned BoringSSL checkout and source guard, with
`D2FA_TEST_API=OFF` and `D2FA_JNI=OFF` forced in its own build directory.
Do not package the peer or substitute it for the production library.

```sh
cmake -S native/profile-gate -B build/profile-gate \
  -DD2FA_BORINGSSL_SOURCE=/absolute/path/to/pinned/boringssl \
  -DCMAKE_BUILD_TYPE=Release
cmake --build build/profile-gate --config Release --target d2fa_profile_gate --parallel 2
ctest --test-dir build/profile-gate -C Release --output-on-failure
```

On Windows, use an x64 Visual Studio generator. The executable is placed beside
the production-configuration DLL. Local builds should run sequentially with
other transfer tests to limit RAM use. No Android tooling is needed.

Each connection performs fresh SPAKE2 using a synthetic code and IDs. Alice
derives its own RFC 9258 imported credential through public pinned-library APIs;
the production Bob never exports its key. The synthetic derived secret is
cleansed after credential construction; this is not a guarantee of erasing all
library or process-memory copies.

Five negative cases vary one setting from the valid TLS 1.3/P-256 profile:

- Missing ALPN.
- Wrong ALPN.
- Correct ALPN plus an extra offered protocol.
- X25519 as the only supported group.
- P-384 as the only supported group.

Three additional credential-binding cases complete normal matching PAKE first,
then change just one Alice input to the RFC 9258 importer: the context's session
ID, the A/B transcript order, or the external PSK identity's Watch ID. TLS version,
group and ALPN remain valid. These are deliberately mismatched imported
credentials, **not** additional correct-imported-PSK profile cases. They check
that successful PAKE cannot silently authenticate a differently bound TLS peer.

Five campaigns bracket each negative case with successful controls that exchange
a synthetic application marker: 25 profile and 15 credential-binding negative
cases, plus 80 controls. A negative case passes only on `d2fa_tls_step == -1`
from Bob, followed by rejected read,
write and TLS restart calls. A peer-side failure, setup failure, exhausted
iteration/byte budget or CTest timeout fails the gate. Handles use RAII cleanup;
no wire bytes, credentials or OpenSSL error details are printed.

This covers an authenticated peer proposing forbidden ALPN/group settings. It
does not complete the entire forbidden-TLS matrix: TLS 1.2 with a valid imported
PSK, certificate fallback, PSK-only key exchange, resumption and early data need
separate evidence. It does not test the Android product, BLE transport, physical
Watch acceptance, a complete MITM campaign, post-quantum security or arbitrary
malicious implementations.
