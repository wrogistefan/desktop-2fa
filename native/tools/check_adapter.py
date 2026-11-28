"""Synthetic adapter integration gate. No production keys, accounts or sockets.

Optional JNI peer is the exact pinned Watch host PoC, over private child pipes.
It is not the Android product binding. All failures have static diagnostics.
"""

from __future__ import annotations

import argparse
import os
import runpy
import secrets
import struct
import sys
import tempfile
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
from desktop_2fa.transfer.native import NativeError, NativeLibrary  # noqa: E402


def require(condition: Any) -> None:
    if not condition:
        raise RuntimeError("Synthetic adapter integration failed")


class Alice:
    def __init__(self, library: NativeLibrary, peer: Any = None) -> None:
        self.library = library
        self.peer = peer
        self.handle = 0

    def create(self, role: int, sid: bytes, wid: bytes, code: bytes) -> None:
        if self.peer:
            self.handle = struct.unpack(
                ">Q", self.peer.rpc(1, struct.pack(">i", role) + sid + wid + code)
            )[0]
        else:
            self.handle = self.library._lib.d2fa_create(role, sid, 16, wid, 16, code, 8)
        require(self.handle)

    def integer(self, opcode: int, name: str, data: bytes | None = None) -> int:
        if self.peer:
            return int(self.peer.integer(opcode, self.handle, data or b""))
        args = () if data is None else (data, len(data))
        return int(getattr(self.library._lib, "d2fa_" + name)(self.handle, *args))

    def array(self, opcode: int, name: str, size: int) -> bytes | None:
        if self.peer:
            tail = b"" if opcode == 2 else struct.pack(">i", size)
            return self.peer.array(opcode, self.handle, tail)
        ffi = self.library._ffi
        out = ffi.new("unsigned char[]", size)
        try:
            count = int(
                getattr(self.library._lib, "d2fa_" + name)(self.handle, out, size)
            )
            require(-1 <= count <= size)
            return None if count < 0 else bytes(ffi.buffer(out, count))
        finally:
            ffi.buffer(out, size)[:] = b"\0" * size

    def close(self) -> None:
        if self.handle:
            if self.peer:
                self.peer.rpc(11, struct.pack(">Q", self.handle))
            else:
                self.library._lib.d2fa_close(self.handle)
            self.handle = 0


def exchange(library: NativeLibrary, peer: Any, case: str, fragment: int) -> None:
    alice = Alice(library, peer)
    sid, wid = secrets.token_bytes(16), secrets.token_bytes(16)
    code = b"00123456"  # Explicitly synthetic, including leading zeroes.
    alice.create(1 if case == "role" else 0, sid, wid, code)
    try:
        with library.desktop(
            sid,
            b"x" * 16 if case == "context" else wid,
            bytearray(b"00123457" if case == "code" else code),
        ) as bob:
            a_message = alice.array(2, "message", 32)
            require(a_message is not None and len(a_message) == 32)
            require(alice.integer(3, "finish", bob.message()) == 1)
            bob.finish(a_message)

            def pump() -> None:
                for _ in range(65537):
                    data = alice.array(7, "tls_drain", 16384)
                    require(data is not None)
                    if not data:
                        break
                    for offset in range(0, len(data), fragment):
                        bob.feed(data[offset : offset + fragment])
                else:
                    require(False)
                for _ in range(65537):
                    data = bob.drain()
                    if not data:
                        break
                    for offset in range(0, len(data), fragment):
                        chunk = data[offset : offset + fragment]
                        require(alice.integer(16, "tls_feed", chunk) == len(chunk))
                else:
                    require(False)

            def handshake() -> None:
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
            if case != "valid":
                return  # Caller must fail a negative case that authenticated.
            for reconnect in range(2):
                marker = b"synthetic adapter marker"
                require(bob.write(marker) == len(marker))
                pump()
                require(alice.array(9, "tls_read", 16384) == marker)
                require(alice.integer(18, "tls_write", marker) == len(marker))
                pump()
                require(bob.read() == marker)
                if reconnect == 0:
                    require(alice.integer(10, "disconnect") == 1)
                    bob.disconnect()
                    handshake()  # Full new TLS, same imported credential, no PAKE.
    finally:
        alice.close()


def run(args: argparse.Namespace) -> None:
    library = NativeLibrary(args.library.resolve())
    with tempfile.TemporaryDirectory(prefix="d2fa-adapter-synthetic-") as temp:
        keylog = Path(temp) / "must-not-exist.keys"
        previous = os.environ.get("SSLKEYLOGFILE")
        os.environ["SSLKEYLOGFILE"] = str(keylog)
        peer = None
        try:
            if args.jar:
                # CI verifies this pinned checkout against its manifest first.
                module = runpy.run_path(
                    str(args.watch_source / "native/poc/interop.py")
                )
                peer = module["Peer"](
                    args.java,
                    args.jar.resolve(),
                    args.library.resolve(),
                    os.environ.copy(),
                )
            for iteration in range(args.count):
                exchange(library, peer, "valid", 1 if iteration == 0 else 16384)
            for case in ("code", "context", "role"):
                rejected = False
                try:
                    exchange(library, peer, case, 16384)
                except (NativeError, RuntimeError):
                    rejected = True
                require(rejected)
            require(not keylog.exists())
        finally:
            if peer:
                peer.close()
            if previous is None:
                os.environ.pop("SSLKEYLOGFILE", None)
            else:
                os.environ["SSLKEYLOGFILE"] = previous


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--library", type=Path, required=True)
    parser.add_argument("--count", type=int, default=1000)
    parser.add_argument("--jar", type=Path)
    parser.add_argument("--watch-source", type=Path)
    parser.add_argument("--java", default="java")
    arguments = parser.parse_args()
    if not 1 <= arguments.count <= 10000 or (
        arguments.jar and not arguments.watch_source
    ):
        parser.error("Invalid synthetic gate configuration")
    try:
        run(arguments)
    except Exception:
        print("FAIL: synthetic adapter gate (details redacted)")
        sys.exit(1)
    print("PASS: synthetic adapter exchanges, reconnect, rejection and keylog guard")
