"""Synthetic real-CABI loopback preflight/TLS gate; never uses account data."""

from __future__ import annotations

import argparse
import asyncio
import base64
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
from check_adapter import Alice, require  # noqa: E402

from desktop_2fa.transfer.native import NativeLibrary  # noqa: E402
from desktop_2fa.transfer.pairing import authenticate  # noqa: E402
from desktop_2fa.transfer.protocol.codec import PROFILE  # noqa: E402
from desktop_2fa.transfer.protocol.framing import frame  # noqa: E402
from desktop_2fa.transfer.protocol.messages import (  # noqa: E402
    encode_message,
    parse_preflight,
)
from desktop_2fa.transfer.transport import Listener  # noqa: E402


async def watch_tls(alice, reader, writer) -> None:
    require(await asyncio.to_thread(alice.integer, 4, "tls_start") == 1)
    while True:
        done = await asyncio.to_thread(alice.integer, 5, "tls_step")
        require(done in (0, 1))
        while True:
            data = await asyncio.to_thread(alice.array, 7, "tls_drain", 16384)
            require(data is not None)
            if not data:
                break
            writer.write(data)
            await writer.drain()
        if done:
            return
        data = await reader.read(16384)
        require(data)
        require(
            await asyncio.to_thread(alice.integer, 16, "tls_feed", data) == len(data)
        )


async def exchange(
    library: NativeLibrary, desktop_callback=None, watch_callback=None, expires_at=None
) -> None:
    sid, wid = "1" * 32, "2" * 32
    alice = Alice(library)
    reader = writer = None
    async with await Listener.listen("127.0.0.1") as listener:
        try:
            reader, writer = await asyncio.open_connection(
                "127.0.0.1", listener.endpoint.port
            )
            connection = await listener.accept(
                deadline=asyncio.get_running_loop().time() + 5
            )

            async def watch() -> None:
                async def send(kind: str, **values: object) -> None:
                    payload = encode_message(
                        {"v": 1, "type": kind, **values}, sender="watch", preflight=True
                    )
                    # Fragment the prefix deliberately, without renewing deadlines.
                    packet = frame(payload, limit=2048)
                    for chunk in (packet[:1], packet[1:3], packet[3:]):
                        writer.write(chunk)
                        await writer.drain()

                async def receive():
                    length = int.from_bytes(await reader.readexactly(4), "big")
                    require(1 <= length <= 2048)
                    return parse_preflight(
                        await reader.readexactly(length), sender="desktop"
                    )

                await send("START", profile=PROFILE, expected_sid=sid, wid=wid)
                challenge = await receive()
                require(
                    challenge.kind == "CHALLENGE" and challenge.data()["sid"] == sid
                )
                await asyncio.to_thread(
                    alice.create, 0, bytes.fromhex(sid), bytes.fromhex(wid), b"00123456"
                )
                message = await asyncio.to_thread(alice.array, 2, "message", 32)
                require(message is not None)
                await send(
                    "PAKE_A",
                    sid=sid,
                    wid=wid,
                    message=base64.b64encode(message).decode("ascii"),
                )
                second = await receive()
                require(second.kind == "PAKE_B")
                require(
                    await asyncio.to_thread(
                        alice.integer,
                        3,
                        "finish",
                        base64.b64decode(second.data()["message"]),
                    )
                    == 1
                )
                await watch_tls(alice, reader, writer)
                if watch_callback is not None:
                    await watch_callback(alice, reader, writer)

            async def desktop() -> None:
                async def code(prompt):
                    require(prompt.watch_id == wid)
                    return bytearray(b"00123456")

                owner = await authenticate(
                    connection,
                    session_id=sid,
                    expires_at=(
                        expires_at
                        if expires_at is not None
                        else asyncio.get_running_loop().time() + 900
                    ),
                    library=library,
                    request_code=code,
                )
                # No app data is emitted by authenticate(). Native I/O is open
                # only now; the shared adapter's separate gate tests markers.
                try:
                    if desktop_callback is not None:
                        await desktop_callback(owner)
                finally:
                    await owner.aclose()

            tasks = [asyncio.create_task(watch()), asyncio.create_task(desktop())]
            try:
                async with asyncio.timeout(20):
                    await asyncio.gather(*tasks)
            finally:
                for task in tasks:
                    task.cancel()
                await asyncio.gather(*tasks, return_exceptions=True)
        finally:
            await asyncio.to_thread(alice.close)
            if writer is not None:
                writer.close()
                await writer.wait_closed()


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--library", type=Path, required=True)
    parser.add_argument("--count", type=int, default=25)
    args = parser.parse_args()
    require(1 <= args.count <= 1000)
    library = NativeLibrary(args.library.resolve())

    async def run() -> None:
        for _ in range(args.count):
            await exchange(library)

    asyncio.run(run())
    print(f"Synthetic loopback preflight/TLS gate passed: {args.count}")


if __name__ == "__main__":
    try:
        main()
    except Exception:
        print("Synthetic loopback preflight/TLS gate failed", file=sys.stderr)
        sys.exit(1)
