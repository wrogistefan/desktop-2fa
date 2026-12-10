"""Synthetic loopback Watch peer using real production C ABI and TLS.

Developer tooling only. No account output or persistent storage. The receipt
journal models receiver decisions in memory, not Watch durability.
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
from check_pairing import peer_work, watch_tls  # noqa: E402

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

SCENARIOS = (
    "saved",
    "declined",
    "locked",
    "storage-error",
    "bad-version",
    "corrupt",
    "lost-result",
    "unknown-retry",
    "cancel",
)


class WatchSimulator:
    """One synthetic receiver: exact receipts, bounded frames and fresh TLS resume."""

    def __init__(self, library, scenario="saved"):
        require(scenario in SCENARIOS)
        self.alice = Alice(library)
        self.scenario = scenario
        self.sid = None
        self.wid = secrets.token_hex(16)
        self.offer = None
        self.receipt = None
        self.commits = 0
        self.plain = bytearray()
        self.reader = self.writer = None

    async def preflight(self, kind, **values):
        self.writer.write(
            frame(
                encode_message(
                    {"v": 1, "type": kind, **values}, sender="watch", preflight=True
                ),
                limit=2048,
            )
        )
        await self.writer.drain()

    async def preflight_reply(self, kind):
        size = int.from_bytes(await self.reader.readexactly(4), "big")
        require(1 <= size <= 2048)
        value = parse_preflight(await self.reader.readexactly(size), sender="desktop")
        require(value.kind == kind)
        return value.data()

    async def drain(self):
        while True:
            data = await peer_work(self.alice.array, 7, "tls_drain", CHUNK)
            require(data is not None)
            if not data:
                return
            self.writer.write(data)
            await self.writer.drain()

    async def send_raw(self, payload):
        packet = frame(payload)
        # Bound each native write, including large frames.
        offset = 0
        while offset < len(packet):
            count = await peer_work(
                self.alice.integer, 18, "tls_write", packet[offset : offset + CHUNK]
            )
            require(0 < count <= min(CHUNK, len(packet) - offset))
            offset += count
            await self.drain()

    async def send(self, kind, **values):
        await self.send_raw(
            encode_message({"v": 1, "type": kind, **values}, sender="watch")
        )

    async def receive(self):
        while True:
            if len(self.plain) >= 4:
                size = int.from_bytes(self.plain[:4], "big")
                require(1 <= size <= MAX_FRAME)
                if len(self.plain) >= size + 4:
                    payload = bytes(self.plain[4 : size + 4])
                    self.plain[: size + 4] = b"\0" * (size + 4)
                    del self.plain[: size + 4]
                    return payload
            data = await peer_work(self.alice.array, 9, "tls_read", CHUNK)
            require(data is not None)
            if data:
                self.plain.extend(data)
                require(len(self.plain) <= MAX_FRAME + 4 + CHUNK)
            else:
                await self.drain()
                data = await self.reader.read(CHUNK)
                if not data:
                    raise ConnectionError("Synthetic receiver reached EOF")
                require(
                    await peer_work(self.alice.integer, 16, "tls_feed", data)
                    == len(data)
                )

    async def connect(self, port, *, resume=False):
        self.reader, self.writer = await asyncio.open_connection("127.0.0.1", port)
        if resume:
            await self.preflight("RESUME", profile=PROFILE, sid=self.sid, wid=self.wid)
            reply = await self.preflight_reply("RESUME_OK")
            require(reply["sid"] == self.sid and reply["wid"] == self.wid)
        else:
            await self.preflight(
                "START", profile=PROFILE, expected_sid=None, wid=self.wid
            )
            challenge = await self.preflight_reply("CHALLENGE")
            require(challenge["wid"] == self.wid)
            self.sid = challenge["sid"]
            await peer_work(
                self.alice.create,
                0,
                bytes.fromhex(self.sid),
                bytes.fromhex(self.wid),
                b"00123456",
            )
            message = await peer_work(self.alice.array, 2, "message", 32)
            require(message is not None)
            await self.preflight(
                "PAKE_A",
                sid=self.sid,
                wid=self.wid,
                message=base64.b64encode(message).decode("ascii"),
            )
            reply = await self.preflight_reply("PAKE_B")
            require(reply["sid"] == self.sid and reply["wid"] == self.wid)
            require(
                await peer_work(
                    self.alice.integer, 3, "finish", base64.b64decode(reply["message"])
                )
                == 1
            )
        await watch_tls(self.alice, self.reader, self.writer)
        await self.send("HELLO", session_id=self.sid)
        require(
            parse_application(await self.receive(), sender="desktop").kind == "READY"
        )

    def make_receipt(self):
        return dict(
            transfer_id=self.offer.transfer_id,
            offer_sha256=self.offer.sha256,
            added_item_ids=[a.item_id for a in self.offer.accounts],
            skipped_item_ids=[],
        )

    async def disconnect(self):
        require(await peer_work(self.alice.integer, 10, "disconnect") == 1)
        self.writer.close()
        await self.writer.wait_closed()
        self.plain[:] = b"\0" * len(self.plain)
        self.plain.clear()

    async def run(self, port):
        try:
            async with asyncio.timeout(45):
                await self.connect(port)
                self.offer = parse_offer(await self.receive())
                # Refuse to model storage for anything other than explicit test data.
                require(
                    all(
                        a.issuer == "Synthetic" and a.account.startswith("synthetic-")
                        for a in self.offer.accounts
                    )
                )
                if self.scenario in {"locked", "storage-error"}:
                    await self.send(
                        "ERROR",
                        transfer_id=self.offer.transfer_id,
                        code=(
                            "VAULT_LOCKED"
                            if self.scenario == "locked"
                            else "STORAGE_ERROR"
                        ),
                    )
                    return
                if self.scenario == "declined":
                    await self.send("CANCELLED", transfer_id=self.offer.transfer_id)
                    return
                if self.scenario == "bad-version":
                    await self.send_raw(b'{"v":2,"type":"RESULT"}')
                    return
                if self.scenario == "corrupt":
                    await self.send_raw(b"\xff{broken")
                    return
                if self.scenario == "cancel":
                    while True:
                        message = parse_application(
                            await self.receive(), sender="desktop"
                        )
                        if message.kind == "PING":
                            await self.send("PONG")
                        elif message.kind == "CANCEL":
                            await self.send(
                                "CANCELLED", transfer_id=self.offer.transfer_id
                            )
                            return
                await self.send("REVIEW", **self.make_receipt())
                if self.scenario == "lost-result":
                    self.receipt = self.make_receipt()
                    self.commits += 1
                if self.scenario in {"lost-result", "unknown-retry"}:
                    await self.disconnect()
                    # No repeated PAKE. Desktop accepts a fresh TLS connection.
                    await asyncio.sleep(0.2)
                    await self.connect(port, resume=True)
                    status = parse_application(await self.receive(), sender="desktop")
                    require(
                        status.kind == "STATUS"
                        and status.data()["transfer_id"] == self.offer.transfer_id
                        and status.data()["offer_sha256"] == self.offer.sha256
                    )
                    if self.receipt is None:
                        await self.send("UNKNOWN", transfer_id=self.offer.transfer_id)
                        retry = await self.receive()
                        require(retry == self.offer.payload)
                        await self.send("REVIEW", **self.make_receipt())
                if self.receipt is None:
                    self.receipt = self.make_receipt()
                    self.commits += 1
                await self.send("RESULT", **self.receipt)
                # Keep the connection alive until Desktop explicitly ends it.
                while True:
                    message = parse_application(await self.receive(), sender="desktop")
                    if message.kind == "PING":
                        await self.send("PONG")
                    elif message.kind == "STATUS":
                        await self.send("RESULT", **self.receipt)
                    elif message.kind == "CANCEL":
                        await self.send(
                            "ERROR", code="TOO_LATE", transfer_id=self.offer.transfer_id
                        )
        except (ConnectionError, asyncio.IncompleteReadError):
            # EOF after the expected terminal reply is normal in this test peer.
            if self.receipt is None:
                raise
        finally:
            try:
                if self.writer is not None:
                    self.writer.close()
                    await self.writer.wait_closed()
            finally:
                await peer_work(self.alice.close)
                self.offer = self.receipt = None
                self.plain[:] = b"\0" * len(self.plain)
                self.plain.clear()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--library", type=Path, required=True)
    parser.add_argument("--port", type=int, required=True)
    parser.add_argument("--scenario", choices=SCENARIOS, default="saved")
    args = parser.parse_args()
    require(1 <= args.port <= 65535)
    simulator = WatchSimulator(NativeLibrary(args.library.resolve()), args.scenario)
    asyncio.run(simulator.run(args.port))
    print("Synthetic Watch scenario completed")


if __name__ == "__main__":
    try:
        main()
    except Exception:
        print("Synthetic Watch scenario failed", file=sys.stderr)
        sys.exit(1)
