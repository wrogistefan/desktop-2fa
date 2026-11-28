"""Synthetic fresh TCP/full TLS RESUME, without another PAKE or account data."""

from __future__ import annotations

import argparse
import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
from check_adapter import require  # noqa: E402
from check_pairing import exchange, watch_tls  # noqa: E402

from desktop_2fa.transfer.native import NativeLibrary  # noqa: E402
from desktop_2fa.transfer.pairing import authenticate_resume  # noqa: E402
from desktop_2fa.transfer.protocol.codec import PROFILE  # noqa: E402
from desktop_2fa.transfer.protocol.framing import frame  # noqa: E402
from desktop_2fa.transfer.protocol.messages import (
    encode_message,
    parse_preflight,
)  # noqa: E402
from desktop_2fa.transfer.transport import Listener  # noqa: E402


async def check(library: NativeLibrary) -> None:
    endpoint = asyncio.get_running_loop().create_future()

    async def desktop(previous) -> None:
        previous.connection.close()
        require(previous.channel is not None)
        await asyncio.to_thread(previous.channel.disconnect)
        async with await Listener.listen("127.0.0.1") as listener:
            endpoint.set_result(listener.endpoint.port)
            expiry = asyncio.get_running_loop().time() + 15
            connection = await listener.accept(deadline=expiry)
            owner = await authenticate_resume(
                connection, previous=previous, expires_at=expiry, accept=lambda: True
            )
            require(previous.channel is None and owner.channel is not None)
            await owner.aclose()

    async def watch(alice, old_reader, old_writer) -> None:
        require(await asyncio.to_thread(alice.integer, 10, "disconnect") == 1)
        old_writer.close()
        await old_writer.wait_closed()
        reader, writer = await asyncio.open_connection("127.0.0.1", await endpoint)
        try:
            packet = frame(
                encode_message(
                    {
                        "v": 1,
                        "type": "RESUME",
                        "profile": PROFILE,
                        "sid": "1" * 32,
                        "wid": "2" * 32,
                    },
                    sender="watch",
                    preflight=True,
                ),
                limit=2048,
            )
            for chunk in (packet[:1], packet[1:3], packet[3:]):
                writer.write(chunk)
                await writer.drain()
            length = int.from_bytes(await reader.readexactly(4), "big")
            require(1 <= length <= 2048)
            reply = parse_preflight(await reader.readexactly(length), sender="desktop")
            require(
                reply.kind == "RESUME_OK"
                and reply.data()["sid"] == "1" * 32
                and reply.data()["wid"] == "2" * 32
            )
            # Same Alice context/imported credential, fresh full TLS on new TCP.
            await watch_tls(alice, reader, writer)
        finally:
            writer.close()
            await writer.wait_closed()

    await exchange(library, desktop, watch)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--library", type=Path, required=True)
    parser.add_argument("--count", type=int, default=25)
    args = parser.parse_args()
    require(1 <= args.count <= 1000)
    library = NativeLibrary(args.library.resolve())

    async def run() -> None:
        for _ in range(args.count):
            await check(library)

    asyncio.run(run())
    print(f"Synthetic fresh-TCP/full-TLS RESUME gate passed: {args.count}")


if __name__ == "__main__":
    try:
        main()
    except Exception:
        print("Synthetic fresh-TCP/full-TLS RESUME gate failed", file=sys.stderr)
        sys.exit(1)
