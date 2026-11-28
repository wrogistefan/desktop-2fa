"""Real native/manual-loopback owner gate; no Watch consent/storage claims."""

from __future__ import annotations

import argparse
import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
from check_adapter import Alice, require  # noqa: E402
from check_pairing import watch_pairing, watch_tls  # noqa: E402

from desktop_2fa.transfer.lifecycle import Transfer  # noqa: E402
from desktop_2fa.transfer.native import CHUNK, NativeLibrary  # noqa: E402
from desktop_2fa.transfer.protocol.codec import (
    MAX_FRAME,
    PROFILE,
    parse_offer,
)  # noqa: E402
from desktop_2fa.transfer.protocol.framing import frame  # noqa: E402
from desktop_2fa.transfer.protocol.messages import (
    encode_message,
    parse_application,
    parse_preflight,
)  # noqa: E402
from desktop_2fa.transfer.session import Action, Event, Outcome, Phase  # noqa: E402


async def check(library: NativeLibrary, *, resume: bool = False) -> None:
    source = parse_offer(
        encode_message(
            {
                "v": 1,
                "type": "OFFER",
                "transfer_id": "3" * 32,
                "accounts": [
                    {
                        "item_id": "4" * 32,
                        "kind": "totp",
                        "issuer": "Synthetic",
                        "account": "synthetic",
                        "secret": "AA",
                        "algorithm": "SHA1",
                        "digits": 6,
                        "period": 30,
                    }
                ],
            },
            sender="desktop",
        )
    )
    endpoint = asyncio.get_running_loop().create_future()
    prompted = []
    offline = asyncio.Event()

    async def code(prompt):
        require(prompt.session_id == transfer.session.session_id)
        prompted.append(True)
        return bytearray(b"00123456")

    def changed(status):
        if status.conversation.phase == Phase.OFFLINE:
            offline.set()
        if status.endpoint is not None and not endpoint.done():
            endpoint.set_result(status.endpoint)
        if status.conversation.phase == Phase.CONFIRMED:
            require(
                transfer.post(
                    Event(
                        Action.END,
                        status.conversation.generation,
                        status.conversation.session_id,
                    )
                )
            )

    transfer = Transfer(
        "127.0.0.1",
        source,
        library=library,
        request_code=code,
        changed=changed,
        advertise=False,
    )
    original_deadline = transfer.session.termination_deadline
    alice = Alice(library)
    writer = None

    async def peer() -> None:
        nonlocal writer
        address = await endpoint
        reader, writer = await asyncio.open_connection(address.address, address.port)
        resumed = False

        async def application(alice, reader, writer):
            async def drain():
                while True:
                    data = await asyncio.to_thread(alice.array, 7, "tls_drain", CHUNK)
                    require(data is not None)
                    if not data:
                        return
                    writer.write(data)
                    await writer.drain()

            async def send(payload):
                packet = frame(payload)
                # Small messages fit in one TLS write, which must consume them fully.
                count = await asyncio.to_thread(alice.integer, 18, "tls_write", packet)
                require(count == len(packet))
                await drain()

            plain = bytearray()

            async def receive():
                while True:
                    if len(plain) >= 4:
                        length = int.from_bytes(plain[:4], "big")
                        require(1 <= length <= MAX_FRAME)
                        if len(plain) >= length + 4:
                            value = bytes(plain[4 : length + 4])
                            plain[: length + 4] = b"\0" * (length + 4)
                            del plain[: length + 4]
                            return value
                    data = await asyncio.to_thread(alice.array, 9, "tls_read", CHUNK)
                    require(data is not None)
                    if data:
                        plain.extend(data)
                        require(len(plain) <= MAX_FRAME + 4 + CHUNK)
                    else:
                        await drain()
                        encrypted = await reader.read(CHUNK)
                        require(encrypted)
                        require(
                            await asyncio.to_thread(
                                alice.integer, 16, "tls_feed", encrypted
                            )
                            == len(encrypted)
                        )

            await send(
                encode_message(
                    {
                        "v": 1,
                        "type": "HELLO",
                        "session_id": transfer.session.session_id,
                    },
                    sender="watch",
                )
            )
            require(
                parse_application(await receive(), sender="desktop").kind == "READY"
            )
            if resumed:
                status = parse_application(await receive(), sender="desktop")
                require(
                    status.kind == "STATUS"
                    and status.data()["transfer_id"] == source.transfer_id
                )
            else:
                require(await receive() == source.payload)
                if resume:
                    require(
                        await asyncio.to_thread(alice.integer, 10, "disconnect") == 1
                    )
                    writer.close()
                    await writer.wait_closed()
                    return
            await send(
                encode_message(
                    {
                        "v": 1,
                        "type": "RESULT",
                        "transfer_id": source.transfer_id,
                        "offer_sha256": source.sha256,
                        "added_item_ids": ["4" * 32],
                        "skipped_item_ids": [],
                    },
                    sender="watch",
                )
            )

        await watch_pairing(
            alice,
            reader,
            writer,
            sid=transfer.session.session_id,
            wid="2" * 32,
            callback=application,
        )
        if resume:
            await offline.wait()
            resumed = True
            reader, writer = await asyncio.open_connection(
                address.address, address.port
            )
            writer.write(
                frame(
                    encode_message(
                        {
                            "v": 1,
                            "type": "RESUME",
                            "profile": PROFILE,
                            "sid": transfer.session.session_id,
                            "wid": "2" * 32,
                        },
                        sender="watch",
                        preflight=True,
                    ),
                    limit=2048,
                )
            )
            await writer.drain()
            length = int.from_bytes(await reader.readexactly(4), "big")
            require(1 <= length <= 2048)
            reply = parse_preflight(await reader.readexactly(length), sender="desktop")
            require(
                reply.kind == "RESUME_OK"
                and reply.data()["sid"] == transfer.session.session_id
                and reply.data()["wid"] == "2" * 32
            )
            await watch_tls(alice, reader, writer)
            await application(alice, reader, writer)

    tasks = [asyncio.create_task(transfer.run()), asyncio.create_task(peer())]
    try:
        async with asyncio.timeout(20):
            result, _ = await asyncio.gather(*tasks)
        require(result.conversation.outcome == Outcome.SAVED)
        require(
            result.conversation.receipt is not None
            and result.conversation.receipt.added == ("4" * 32,)
        )
        require(result.conversation.problem is None and result.problem is None)
        require(
            result.endpoint is None and not result.advertised and len(prompted) == 1
        )
        require(transfer.session.termination_deadline == original_deadline)
        require(result.conversation.generation == (3 if resume else 2))
    finally:
        transfer.stop()
        for task in tasks:
            task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)
        await asyncio.to_thread(alice.close)
        if writer is not None:
            writer.close()
            await writer.wait_closed()


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--library", type=Path, required=True)
    parser.add_argument("--count", type=int, default=25)
    parser.add_argument("--resume", action="store_true")
    args = parser.parse_args()
    require(1 <= args.count <= 1000)
    library = NativeLibrary(args.library.resolve())

    async def run():
        for _ in range(args.count):
            await check(library, resume=args.resume)

    asyncio.run(run())
    print(
        f"Synthetic manual-LAN lifecycle {'RESUME' if args.resume else 'initial'} gate passed: {args.count}"
    )


if __name__ == "__main__":
    try:
        main()
    except Exception:
        print("Synthetic manual-LAN lifecycle gate failed", file=sys.stderr)
        sys.exit(1)
