"""Synthetic completed-transcript replay and concurrent-session mixing gate.

Only Desktop Python test tooling is changed. Uses the existing real C ABI,
loopback sockets and public/encrypted handshake bytes, never accounts or K/PSK.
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
from check_adversarial import ObservedLibrary, hostile_tls  # noqa: E402
from check_pairing import peer_work, watch_pairing  # noqa: E402

from desktop_2fa.transfer.native import NativeLibrary  # noqa: E402
from desktop_2fa.transfer.pairing import PairingError, authenticate  # noqa: E402
from desktop_2fa.transfer.protocol.codec import PROFILE  # noqa: E402
from desktop_2fa.transfer.protocol.framing import frame  # noqa: E402
from desktop_2fa.transfer.protocol.messages import (  # noqa: E402
    encode_message,
    parse_preflight,
)
from desktop_2fa.transfer.transport import Listener  # noqa: E402

MAX_TRANSCRIPT = 65536


async def send(writer, kind, **values):
    packet = frame(
        encode_message(
            {"v": 1, "type": kind, **values}, sender="watch", preflight=True
        ),
        limit=2048,
    )
    writer.write(packet)
    await writer.drain()


async def receive(reader, kind, sid, wid):
    length = int.from_bytes(await reader.readexactly(4), "big")
    require(1 <= length <= 2048)
    message = parse_preflight(await reader.readexactly(length), sender="desktop")
    require(message.kind == kind)
    require(message.data()["sid"] == sid and message.data()["wid"] == wid)
    return message


class RecordingWriter:
    def __init__(self, writer):
        self.writer = writer
        self.data = bytearray()

    def write(self, data):
        require(len(self.data) + len(data) <= MAX_TRANSCRIPT)
        self.data.extend(data)
        self.writer.write(data)

    async def drain(self):
        await self.writer.drain()


async def attempt(library, sid, wid, peer, *, accepted, prompted=True):
    """Require the Desktop outcome independently of any peer-side exception."""
    observed = ObservedLibrary(library)
    submitted = []
    tasks = []
    writer = connection = None
    authenticated = False
    async with await Listener.listen("127.0.0.1") as listener:
        try:
            reader, writer = await asyncio.open_connection(
                "127.0.0.1", listener.endpoint.port
            )
            connection = await listener.accept(
                deadline=asyncio.get_running_loop().time() + 5
            )

            async def desktop():
                nonlocal authenticated

                async def code(prompt):
                    require(prompt.session_id == sid and prompt.watch_id == wid)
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
                else:
                    authenticated = True
                    await owner.aclose()

            tasks = [
                asyncio.create_task(desktop()),
                asyncio.create_task(peer(reader, writer)),
            ]
            async with asyncio.timeout(20):
                await asyncio.gather(*tasks)
            require(authenticated is accepted)
            require(connection.closed)
            require(len(submitted) == int(prompted))
            require(len(observed.channels) == int(prompted))
            require(all(value == bytes(8) for value in submitted))
            require(all(channel._state == "closed" for channel in observed.channels))
        finally:
            for task in tasks:
                task.cancel()
            await asyncio.gather(*tasks, return_exceptions=True)
            if connection is not None:
                await connection.aclose()
            if writer is not None:
                writer.close()
                try:
                    await writer.wait_closed()
                except ConnectionError:
                    # A rejected pipelined transcript may reset the TCP stream
                    # on Windows. The independent outcome assertions above,
                    # not a cleanup reset, establish authentication rejection.
                    pass


async def capture(library, sid, wid):
    """Capture Watch-role bytes only after both endpoints complete full TLS."""
    alice = Alice(library)
    transcript = None

    async def peer(reader, writer):
        nonlocal transcript
        recording = RecordingWriter(writer)
        await watch_pairing(alice, reader, recording, sid=sid, wid=wid)
        transcript = bytes(recording.data)

    try:
        await attempt(library, sid, wid, peer, accepted=True)
        require(transcript is not None and 0 < len(transcript) <= MAX_TRANSCRIPT)
        return transcript
    finally:
        await peer_work(alice.close)


def rebind(transcript, sid, wid):
    """Keep the captured point/TLS bytes; rewrite only public preflight IDs."""
    offset = 0
    packets = []
    for kind in ("START", "PAKE_A"):
        length = int.from_bytes(transcript[offset : offset + 4], "big")
        require(1 <= length <= 2048)
        end = offset + 4 + length
        require(end <= len(transcript))
        message = parse_preflight(transcript[offset + 4 : end], sender="watch")
        require(message.kind == kind)
        data = message.data()
        if kind == "START":
            data.update(expected_sid=sid, wid=wid)
        else:
            data.update(sid=sid, wid=wid)
        packets.append(frame(encode_message(data, sender="watch", preflight=True)))
        offset = end
    require(offset < len(transcript))
    return b"".join(packets) + transcript[offset:]


async def replay(library, sid, wid, transcript, *, prompted=True):
    require(0 < len(transcript) <= MAX_TRANSCRIPT)

    async def peer(reader, writer):
        try:
            # Deliberately pipeline the old START, PAKE_A and TLS flights.
            writer.write(transcript)
            await writer.drain()
            received = 0
            while data := await reader.read(16384):
                received += len(data)
                require(received <= MAX_TRANSCRIPT)
        except (ConnectionError, asyncio.IncompleteReadError):
            # Only the independent Desktop rejection establishes success.
            pass

    await attempt(library, sid, wid, peer, accepted=False, prompted=prompted)


async def concurrent(library, *, crossed):
    """Two live sessions, same synthetic code, distinct identities and keys."""
    identities = [(secrets.token_hex(16), secrets.token_hex(16)) for _ in range(2)]
    alices = [Alice(library), Alice(library)]
    messages = [None, None]
    barrier = asyncio.Barrier(2)
    tasks = []

    async def run(index):
        sid, wid = identities[index]
        alice = alices[index]

        async def peer(reader, writer):
            await send(writer, "START", profile=PROFILE, expected_sid=sid, wid=wid)
            await receive(reader, "CHALLENGE", sid, wid)
            await peer_work(
                alice.create, 0, bytes.fromhex(sid), bytes.fromhex(wid), b"00123456"
            )
            message = await peer_work(alice.array, 2, "message", 32)
            require(message is not None and len(message) == 32)
            messages[index] = message
            await barrier.wait()
            point = messages[1 - index if crossed else index]
            require(point is not None)
            await send(
                writer,
                "PAKE_A",
                sid=sid,
                wid=wid,
                message=base64.b64encode(point).decode("ascii"),
            )
            second = await receive(reader, "PAKE_B", sid, wid)
            require(
                await peer_work(
                    alice.integer,
                    3,
                    "finish",
                    base64.b64decode(second.data()["message"], validate=True),
                )
                == 1
            )
            verified = await hostile_tls(alice, reader, writer)
            require(verified is (not crossed))

        await attempt(library, sid, wid, peer, accepted=not crossed)

    try:
        tasks = [asyncio.create_task(run(index)) for index in range(2)]
        async with asyncio.timeout(25):
            await asyncio.gather(*tasks)
    finally:
        for task in tasks:
            task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)
        for alice in alices:
            await peer_work(alice.close)


async def campaign(library):
    sid, wid = secrets.token_hex(16), secrets.token_hex(16)
    transcript = await capture(library, sid, wid)
    await replay(library, sid, wid, transcript)
    fresh_sid, fresh_wid = secrets.token_hex(16), secrets.token_hex(16)
    await replay(library, fresh_sid, fresh_wid, transcript, prompted=False)
    await replay(
        library, fresh_sid, fresh_wid, rebind(transcript, fresh_sid, fresh_wid)
    )
    await concurrent(library, crossed=False)
    await concurrent(library, crossed=True)
    await capture(library, secrets.token_hex(16), secrets.token_hex(16))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--library", type=Path, required=True)
    parser.add_argument("--count", type=int, default=5)
    args = parser.parse_args()
    require(1 <= args.count <= 100)
    library = NativeLibrary(args.library.resolve())

    async def run():
        for _ in range(args.count):
            await campaign(library)

    asyncio.run(run())
    print(f"Synthetic completed replay/session mixing gate passed: {args.count}")


if __name__ == "__main__":
    try:
        main()
    except Exception:
        print("Synthetic completed replay/session mixing gate failed", file=sys.stderr)
        sys.exit(1)
