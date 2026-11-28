"""Real native/TCP synthetic OFFER/RESULT framing; not a Watch consent test."""

from __future__ import annotations

import argparse
import asyncio
import base64
import hashlib
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
from check_adapter import require  # noqa: E402
from check_pairing import exchange  # noqa: E402

from desktop_2fa.transfer.native import CHUNK, NativeLibrary  # noqa: E402
from desktop_2fa.transfer.protocol.codec import MAX_FRAME, parse_offer  # noqa: E402
from desktop_2fa.transfer.protocol.framing import frame  # noqa: E402
from desktop_2fa.transfer.protocol.messages import (
    encode_message,
    parse_application,
)  # noqa: E402
from desktop_2fa.transfer.session import (
    Action,
    Event,
    Outcome,
    Phase,
    Session,
)  # noqa: E402
from desktop_2fa.transfer.stream import Stream  # noqa: E402
from desktop_2fa.transfer.watch_client import Conversation  # noqa: E402


async def check(library: NativeLibrary, conversation: bool = False) -> None:
    ids = [f"{index:032x}" for index in range(50)]
    offer = encode_message(
        {
            "v": 1,
            "type": "OFFER",
            "transfer_id": "3" * 32,
            "accounts": [
                {
                    "item_id": item,
                    "kind": "totp",
                    "issuer": "I" * 256,
                    "account": "A" * 254 + f"{index:02d}",
                    "secret": base64.b32encode(bytes([index + 1]) * 128)
                    .decode()
                    .rstrip("="),
                    "algorithm": "SHA512",
                    "digits": 8,
                    "period": 86400,
                }
                for index, item in enumerate(ids)
            ],
        },
        sender="desktop",
    )
    hello = encode_message(
        {"v": 1, "type": "HELLO", "session_id": "1" * 32}, sender="watch"
    )
    result = encode_message(
        {
            "v": 1,
            "type": "RESULT",
            "transfer_id": "3" * 32,
            "offer_sha256": hashlib.sha256(offer).hexdigest(),
            "added_item_ids": ids,
            "skipped_item_ids": [],
        },
        sender="watch",
    )
    require(len(offer) > CHUNK)
    policy = (
        Session("1" * 32, parse_offer(offer), now=asyncio.get_running_loop().time())
        if conversation
        else None
    )

    async def desktop(owner) -> None:
        if conversation:
            require(policy is not None)

            def changed(snapshot):
                if snapshot.phase == Phase.CONFIRMED:
                    require(
                        actor.post(
                            Event(Action.END, snapshot.generation, snapshot.session_id)
                        )
                    )

            actor = Conversation(policy, owner, changed)
            snapshot = await actor.run()
            require(snapshot.phase == Phase.ENDED and snapshot.outcome == Outcome.SAVED)
            require(snapshot.receipt is not None and len(snapshot.receipt.added) == 50)
            require(snapshot.problem is None)
            return
        stream = Stream(owner)
        deadline = asyncio.get_running_loop().time() + 15
        require(await stream.read_frame(deadline=deadline) == hello)
        await stream.write_frame(offer, deadline=deadline)
        require(await stream.read_frame(deadline=deadline) == result)
        await stream.aclose()

    async def watch(alice, reader, writer) -> None:
        async def drain() -> bool:
            drained = False
            while True:
                data = await asyncio.to_thread(alice.array, 7, "tls_drain", CHUNK)
                require(data is not None)
                if not data:
                    return drained
                writer.write(data)
                await writer.drain()
                drained = True

        async def send(payload: bytes) -> None:
            packet = frame(payload)
            for offset in range(0, len(packet), CHUNK):
                chunk = packet[offset : offset + CHUNK]
                # The same immutable bytes object is retained across WANT.
                for _ in range(100):
                    count = await asyncio.to_thread(
                        alice.integer, 18, "tls_write", chunk
                    )
                    require(count in (0, len(chunk)))
                    output = await drain()
                    if count:
                        break
                    require(output)
                else:
                    require(False)

        await send(hello)
        plain = bytearray()

        async def receive() -> bytes:
            length = None
            while True:
                if length is None and len(plain) >= 4:
                    length = int.from_bytes(plain[:4], "big")
                    require(1 <= length <= MAX_FRAME)
                if length is not None and len(plain) >= length + 4:
                    result = bytes(plain[4 : length + 4])
                    plain[: length + 4] = b"\0" * (length + 4)
                    del plain[: length + 4]
                    return result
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

        if conversation:
            ready = parse_application(await receive(), sender="desktop")
            require(ready.kind == "READY" and ready.data()["session_id"] == "1" * 32)
        require(await receive() == offer)
        plain[:] = b"\0" * len(plain)
        await send(result)

    await exchange(
        library,
        desktop,
        watch,
        expires_at=policy.termination_deadline if policy is not None else None,
    )


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--library", type=Path, required=True)
    parser.add_argument("--count", type=int, default=25)
    parser.add_argument("--conversation", action="store_true")
    args = parser.parse_args()
    require(1 <= args.count <= 1000)
    library = NativeLibrary(args.library.resolve())

    async def run() -> None:
        for _ in range(args.count):
            await check(library, args.conversation)

    asyncio.run(run())
    print(
        f"Synthetic native {'conversation' if args.conversation else 'stream'} OFFER/RESULT gate passed: {args.count}"
    )


if __name__ == "__main__":
    try:
        main()
    except Exception:
        print("Synthetic native stream OFFER/RESULT gate failed", file=sys.stderr)
        sys.exit(1)
