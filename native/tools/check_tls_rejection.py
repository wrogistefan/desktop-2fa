"""Reject ordinary TLS without the imported PSK after synthetic valid PAKE.

This partial host gate does not cover correct-PSK peers with forbidden groups,
ALPN, PSK-only key exchange, resumption or early data. No test API is required.
"""

from __future__ import annotations

import argparse
import secrets
import ssl
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
from check_adapter import Alice, exchange, require  # noqa: E402

from desktop_2fa.transfer.native import (  # noqa: E402
    NativeDisconnected,
    NativeError,
    NativeLibrary,
)


def check(library, version):
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    context.check_hostname = False
    context.verify_mode = ssl.CERT_NONE  # Synthetic hostile client, never product.
    context.minimum_version = context.maximum_version = version
    context.set_alpn_protocols(["desktop2fa-transfer/1"])
    incoming, outgoing = ssl.MemoryBIO(), ssl.MemoryBIO()
    client = context.wrap_bio(incoming, outgoing, server_side=False)
    try:
        client.do_handshake()
    except ssl.SSLWantReadError:
        pass
    hello = outgoing.read()
    require(hello and not outgoing.pending)

    sid, wid = secrets.token_bytes(16), secrets.token_bytes(16)
    alice = Alice(library)
    alice.create(0, sid, wid, b"00123456")
    try:
        with library.desktop(sid, wid, bytearray(b"00123456")) as bob:
            message = alice.array(2, "message", 32)
            require(message is not None)
            require(alice.integer(3, "finish", bob.message()) == 1)
            bob.finish(message)
            bob.start_tls()
            rejected = False
            try:
                bob.feed(hello)
                for _ in range(10):
                    require(not bob.step())
                    response = bob.drain()
                    require(response)
                    incoming.write(response)
                    try:
                        client.do_handshake()
                    except ssl.SSLWantReadError:
                        pass
                    request = outgoing.read()
                    require(request)
                    bob.feed(request)
            except NativeError as error:
                rejected = not isinstance(error, NativeDisconnected)
            require(rejected and bob._state == "closed" and bob._handle == 0)
    finally:
        alice.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--library", type=Path, required=True)
    parser.add_argument("--count", type=int, default=10)
    args = parser.parse_args()
    require(1 <= args.count <= 1000)
    library = NativeLibrary(args.library.resolve())
    for _ in range(args.count):
        exchange(library, None, "valid", 16384)
        for version in (ssl.TLSVersion.TLSv1_2, ssl.TLSVersion.TLSv1_3):
            check(library, version)
        exchange(library, None, "valid", 16384)
    print(f"Synthetic no-PSK TLS rejection gate passed: 2 cases x {args.count}")


if __name__ == "__main__":
    try:
        main()
    except Exception:
        print("Synthetic no-PSK TLS rejection gate failed", file=sys.stderr)
        sys.exit(1)
