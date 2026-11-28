"""Synthetic hostile loopback peers against production Desktop authentication.

No Watch product, account payload, real secrets or replacement crypto. Failure
is established by the Desktop's PairingError, never just a peer-side exception.
"""

from __future__ import annotations

import argparse
import asyncio
import base64
import secrets
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
from check_adapter import Alice, require  # noqa: E402
from check_pairing import exchange, peer_work  # noqa: E402

from desktop_2fa.transfer.native import NativeError, NativeLibrary  # noqa: E402
from desktop_2fa.transfer.pairing import PairingError, authenticate  # noqa: E402
from desktop_2fa.transfer.protocol.codec import PROFILE  # noqa: E402
from desktop_2fa.transfer.protocol.framing import frame  # noqa: E402
from desktop_2fa.transfer.protocol.messages import (  # noqa: E402
    encode_message,
    parse_preflight,
)
from desktop_2fa.transfer.transport import Listener  # noqa: E402

CASES = (
    "foreign-start",
    "foreign-pake-sid",
    "foreign-pake-wid",
    "zero-point",
    "wrong-code",
    "wrong-role",
    "foreign-native-sid",
    "foreign-native-wid",
    "replayed-pake",
    "altered-pake-b",
    "invalid-tls-record",
    "disconnect-after-pake-a",
    "disconnect-after-pake-b",
)


async def hostile_tls(alice, reader, writer) -> bool:
    """Observe native rejection/EOF without treating harness errors as attacks."""
    if await peer_work(alice.integer, 4, "tls_start") != 1:
        return False
    while True:
        result = await peer_work(alice.integer, 5, "tls_step")
        require(result in (-1, 0, 1))
        if result == -1:
            return False
        while True:
            data = await peer_work(alice.array, 7, "tls_drain", 16384)
            if data is None:
                return False
            if not data:
                break
            writer.write(data)
            await writer.drain()
        if result == 1:
            return True
        data = await reader.read(16384)
        if not data:
            return False
        if await peer_work(alice.integer, 16, "tls_feed", data) != len(data):
            return False


class ObservedLibrary:
    def __init__(self, library):
        self.library = library
        self.channels = []

    def desktop(self, *args):
        channel = self.library.desktop(*args)
        self.channels.append(channel)
        return channel


async def attack(library: NativeLibrary, case: str) -> None:
    sid, wid = secrets.token_hex(16), secrets.token_hex(16)
    alien = secrets.token_hex(16)
    alice, old = Alice(library), Alice(library)
    observed = ObservedLibrary(library)
    prompts, submitted = [], []
    tasks = []
    writer = None
    peer_authenticated = False
    desktop_rejected = False
    connection = None

    async with await Listener.listen("127.0.0.1") as listener:
        try:
            reader, writer = await asyncio.open_connection(
                "127.0.0.1", listener.endpoint.port
            )
            connection = await listener.accept(
                deadline=asyncio.get_running_loop().time() + 5
            )

            async def send(kind, **values):
                packet = frame(
                    encode_message(
                        {"v": 1, "type": kind, **values},
                        sender="watch",
                        preflight=True,
                    ),
                    limit=2048,
                )
                for chunk in (packet[:1], packet[1:4], packet[4:]):
                    writer.write(chunk)
                    await writer.drain()

            async def receive():
                length = int.from_bytes(await reader.readexactly(4), "big")
                require(1 <= length <= 2048)
                return parse_preflight(
                    await reader.readexactly(length), sender="desktop"
                )

            async def peer():
                nonlocal peer_authenticated
                try:
                    await send(
                        "START",
                        profile=PROFILE,
                        expected_sid=alien if case == "foreign-start" else sid,
                        wid=wid,
                    )
                    challenge = await receive()
                    require(challenge.kind == "CHALLENGE")
                    await peer_work(
                        alice.create,
                        1 if case == "wrong-role" else 0,
                        bytes.fromhex(alien if case == "foreign-native-sid" else sid),
                        bytes.fromhex(alien if case == "foreign-native-wid" else wid),
                        b"00123457" if case == "wrong-code" else b"00123456",
                    )
                    message = await peer_work(alice.array, 2, "message", 32)
                    require(message is not None and len(message) == 32)
                    if case == "zero-point":
                        message = bytes(32)
                    elif case == "replayed-pake":
                        await peer_work(
                            old.create,
                            0,
                            bytes.fromhex(sid),
                            bytes.fromhex(wid),
                            b"00123456",
                        )
                        message = await peer_work(old.array, 2, "message", 32)
                        require(message is not None)
                    await send(
                        "PAKE_A",
                        sid=alien if case == "foreign-pake-sid" else sid,
                        wid=alien if case == "foreign-pake-wid" else wid,
                        message=base64.b64encode(message).decode("ascii"),
                    )
                    if case == "disconnect-after-pake-a":
                        writer.close()
                        await writer.wait_closed()
                        return
                    second = await receive()
                    require(second.kind == "PAKE_B")
                    if case == "disconnect-after-pake-b":
                        writer.close()
                        await writer.wait_closed()
                        return
                    response = base64.b64decode(second.data()["message"], validate=True)
                    if case == "altered-pake-b":
                        response = bytes([response[0] ^ 1]) + response[1:]
                    finished = await peer_work(alice.integer, 3, "finish", response)
                    if finished != 1:
                        require(case in {"altered-pake-b", "zero-point"})
                        writer.close()
                        await writer.wait_closed()
                        return
                    if case == "invalid-tls-record":
                        # Invalid TLS content type, bounded empty record. No
                        # plaintext account marker is ever introduced here.
                        writer.write(b"\x00\x03\x03\x00\x00")
                        await writer.drain()
                        # A TLS alert or EOF is allowed; only the Desktop's
                        # independent PairingError below establishes rejection.
                        await reader.read(16384)
                        return
                    peer_authenticated = await hostile_tls(alice, reader, writer)
                except (NativeError, ConnectionError, asyncio.IncompleteReadError):
                    # This is not proof of rejection; the Desktop task below
                    # must independently fail and release every owned channel.
                    pass

            async def desktop():
                nonlocal desktop_rejected

                async def code(prompt):
                    prompts.append(prompt)
                    value = bytearray(b"00123456")
                    submitted.append(value)
                    return value

                try:
                    owner = await authenticate(
                        connection,
                        session_id=sid,
                        expires_at=asyncio.get_running_loop().time() + 30,
                        library=observed,
                        request_code=code,
                    )
                except PairingError as error:
                    require(str(error) == "Transfer authentication failed")
                    desktop_rejected = True
                else:
                    await owner.aclose()

            tasks = [asyncio.create_task(peer()), asyncio.create_task(desktop())]
            async with asyncio.timeout(20):
                await asyncio.gather(*tasks)
            require(desktop_rejected and not peer_authenticated)
            require(connection.closed)
            early = case in {"foreign-start", "foreign-pake-sid", "foreign-pake-wid"}
            require(len(prompts) == (0 if early else 1))
            require(len(observed.channels) == (0 if early else 1))
            require(all(value == bytes(8) for value in submitted))
            require(all(channel._state == "closed" for channel in observed.channels))
        finally:
            for task in tasks:
                task.cancel()
            await asyncio.gather(*tasks, return_exceptions=True)
            if connection is not None:
                await connection.aclose()
            await peer_work(alice.close)
            await peer_work(old.close)
            if writer is not None:
                writer.close()
                await writer.wait_closed()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--library", type=Path, required=True)
    parser.add_argument("--count", type=int, default=5)
    args = parser.parse_args()
    require(1 <= args.count <= 100)
    library = NativeLibrary(args.library.resolve())

    async def run():
        for _ in range(args.count):
            await exchange(library)
            for case in CASES:
                await attack(library, case)
            await exchange(library)

    asyncio.run(run())
    print(
        f"Synthetic hostile authentication gate passed: {len(CASES)} cases x {args.count}"
    )


if __name__ == "__main__":
    try:
        main()
    except Exception:
        print("Synthetic hostile authentication gate failed", file=sys.stderr)
        sys.exit(1)
