"""Synthetic CFFI close_notify, fresh TLS and fatal-record regression.

Requires an explicitly non-shipping D2FA_TEST_API library for SSL_shutdown.
Never install this library, expose test APIs in a product or supply real data.
"""

from __future__ import annotations

import argparse
import secrets
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
from check_adapter import Alice, require  # noqa: E402

from desktop_2fa.transfer.native import (  # noqa: E402
    NativeDisconnected,
    NativeError,
    NativeLibrary,
)


def check(library):
    sid, wid = secrets.token_bytes(16), secrets.token_bytes(16)
    alice = Alice(library)
    alice.create(0, sid, wid, b"00123456")
    try:
        with library.desktop(sid, wid, bytearray(b"00123456")) as bob:
            a_message = alice.array(2, "message", 32)
            b_message = bob.message()
            bob.finish(a_message)
            require(alice.integer(3, "finish", b_message) == 1)

            def pump():
                while True:
                    data = alice.array(7, "tls_drain", 16384)
                    require(data is not None)
                    if not data:
                        break
                    bob.feed(data)
                while data := bob.drain():
                    require(alice.integer(16, "tls_feed", data) == len(data))

            def handshake():
                require(alice.integer(4, "tls_start") == 1)
                bob.start_tls()
                a_done = b_done = False
                for _ in range(100):
                    if not a_done:
                        result = alice.integer(5, "tls_step")
                        require(result in (0, 1))
                        a_done = result == 1
                    pump()
                    if not b_done:
                        b_done = bob.step()
                    pump()
                    if a_done and b_done:
                        return
                require(False)

            handshake()
            handle = bob._handle
            require(library._lib.d2fa_test_shutdown(alice.handle) == 1)
            pump()
            ended = False
            try:
                bob.read()
            except NativeDisconnected:
                ended = True
            require(ended and bob._state == "disconnected" and bob._handle == handle)
            for operation in (bob.read, bob.drain, lambda: bob.write(b"synthetic")):
                rejected = False
                try:
                    operation()
                except NativeDisconnected:
                    rejected = True
                require(rejected)
            bob.disconnect()  # Controller cleanup is idempotent after this event.
            require(alice.integer(10, "disconnect") == 1)
            handshake()  # Same credential; no second PAKE; full TLS required.
            marker = b"synthetic close-notify regression"
            require(bob.write(marker) == len(marker))
            pump()
            require(alice.array(9, "tls_read", 16384) == marker)

            # A damaged authenticated record must destroy the credential instead
            # of taking the recoverable channel-end path.
            require(alice.integer(18, "tls_write", marker) == len(marker))
            ciphertext = alice.array(7, "tls_drain", 16384)
            require(ciphertext is not None and len(ciphertext) > 16)
            damaged = bytearray(ciphertext)
            damaged[-1] ^= 1
            bob.feed(bytes(damaged))
            fatal = False
            try:
                bob.read()
            except NativeError as error:
                fatal = not isinstance(error, NativeDisconnected)
            require(fatal and bob._state == "closed" and bob._handle == 0)
    finally:
        alice.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--test-library", type=Path, required=True)
    parser.add_argument("--count", type=int, default=10)
    args = parser.parse_args()
    require(1 <= args.count <= 1000)
    library = NativeLibrary(args.test_library.resolve())
    library._ffi.cdef("int d2fa_test_shutdown(uint64_t);")
    for _ in range(args.count):
        check(library)
    print(
        f"Synthetic CFFI close_notify/fresh-TLS/fatal-record gate passed: {args.count}"
    )


if __name__ == "__main__":
    try:
        main()
    except Exception:
        print("Synthetic CFFI close_notify gate failed", file=sys.stderr)
        sys.exit(1)
