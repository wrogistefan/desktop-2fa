"""Run real Desktop LAN/TLS against synthetic Watch failure scenarios."""

from __future__ import annotations

import argparse
import asyncio
import base64
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
from check_adapter import require  # noqa: E402
from watch_simulator import SCENARIOS, WatchSimulator  # noqa: E402

from desktop_2fa.transfer.lifecycle import Transfer  # noqa: E402
from desktop_2fa.transfer.native import NativeLibrary  # noqa: E402
from desktop_2fa.transfer.protocol.source import build_offer  # noqa: E402
from desktop_2fa.transfer.session import Action, Event, Outcome, Phase  # noqa: E402
from desktop_2fa.vault.models import TotpEntry  # noqa: E402


def synthetic_entries(count):
    return [
        TotpEntry(
            issuer="Synthetic",
            account_name=f"synthetic-{i}",
            secret=base64.b32encode(i.to_bytes(4, "big")).decode(),
            algorithm="SHA512",
            digits=8,
            period=45,
        )
        for i in range(count)
    ]


async def check(library, scenario, count=1):
    ready = asyncio.get_running_loop().create_future()
    statuses = []
    simulator = WatchSimulator(library, scenario)

    async def code(prompt):
        return bytearray(b"00123456")

    def changed(status):
        statuses.append(status)
        if status.endpoint is not None and not ready.done():
            ready.set_result(status.endpoint.port)
        snapshot = status.conversation
        if snapshot.phase in {Phase.CONFIRMED, Phase.RETRY}:
            transfer.post(
                Event(
                    Action.END if snapshot.phase == Phase.CONFIRMED else Action.RETRY,
                    snapshot.generation,
                    snapshot.session_id,
                )
            )
        if scenario == "cancel" and snapshot.phase == Phase.REPLY:
            transfer.post(
                Event(Action.CANCEL, snapshot.generation, snapshot.session_id)
            )

    entries = synthetic_entries(count)
    before = [entry.model_dump() for entry in entries]
    transfer = Transfer(
        "127.0.0.1",
        build_offer(entries),
        library=library,
        request_code=code,
        changed=changed,
        advertise=False,
    )

    async def peer():
        await simulator.run(await ready)

    tasks = [asyncio.create_task(transfer.run()), asyncio.create_task(peer())]
    try:
        async with asyncio.timeout(45):
            result, _ = await asyncio.gather(*tasks)
        expected = (
            Outcome.SAVED
            if scenario in {"saved", "lost-result", "unknown-retry"}
            else (
                Outcome.NOT_SAVED
                if scenario in {"declined", "cancel"}
                else Outcome.UNKNOWN
            )
        )
        require(result.conversation.outcome == expected)
        require(simulator.commits == (1 if expected == Outcome.SAVED else 0))
        require(transfer.session._offer is None and result.endpoint is None)
        require([entry.model_dump() for entry in entries] == before)
        if scenario in {"lost-result", "unknown-retry"}:
            require(any(s.conversation.phase == Phase.STATUS for s in statuses))
        if scenario == "unknown-retry":
            require(any(s.conversation.phase == Phase.RETRY for s in statuses))
    finally:
        transfer.stop(locked=True)
        for task in tasks:
            task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--library", type=Path, required=True)
    args = parser.parse_args()
    library = NativeLibrary(args.library.resolve())

    async def run():
        for scenario in SCENARIOS:
            await check(library, scenario)
            print(f"Synthetic Watch scenario passed: {scenario}", flush=True)
        await check(library, "saved", 50)
        print("Synthetic Watch batch passed: 50", flush=True)

    asyncio.run(run())


if __name__ == "__main__":
    try:
        main()
    except Exception:
        print("Synthetic Watch gate failed", file=sys.stderr)
        sys.exit(1)
