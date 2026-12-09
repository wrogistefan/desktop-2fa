"""Qt ownership of an asyncio transfer loop; no widgets or vault passwords."""

from __future__ import annotations

import asyncio
import threading
from collections.abc import Callable

from PySide6.QtCore import QThread, Signal

from desktop_2fa.transfer.availability import load_installed
from desktop_2fa.transfer.discovery import interfaces
from desktop_2fa.transfer.lifecycle import Transfer
from desktop_2fa.transfer.native import NativeLibrary
from desktop_2fa.transfer.pairing import CodePrompt
from desktop_2fa.transfer.protocol.codec import Offer
from desktop_2fa.transfer.session import Event


class InterfaceWorker(QThread):
    """One explicit, off-GUI enumeration; result contains only OS metadata."""

    found = Signal(object)
    failed = Signal()

    def run(self) -> None:
        try:
            self.found.emit(asyncio.run(interfaces()))
        except Exception:
            self.failed.emit()


class TransferWorker(QThread):
    """Own one session and join all native/network work before finished.

    Only immutable, secret-free status crosses the result signal. Code input
    crosses as a controlled mutable buffer and is cleared after consumption.
    GUI calls schedule controls on the owning loop, never call native code.
    """

    changed = Signal(object)
    prompted = Signal()
    prompt_closed = Signal()
    unavailable = Signal()

    def __init__(
        self,
        address: str,
        offer: Offer,
        *,
        advertise: bool,
        loader: Callable[[], NativeLibrary] = load_installed,
    ) -> None:
        super().__init__()
        self._address = address
        self._offer: Offer | None = offer
        self._advertise = advertise
        self._loader = loader
        self._stopped = threading.Event()
        self._loop: asyncio.AbstractEventLoop | None = None
        self._transfer: Transfer | None = None
        self._code: asyncio.Future[bytearray] | None = None
        self._code_lock = threading.Lock()
        self._pending_code: bytearray | None = None

    def _schedule(self, operation: Callable[[], None]) -> None:
        loop = self._loop
        if loop is not None:
            try:
                loop.call_soon_threadsafe(operation)
            except RuntimeError:
                pass  # The worker may have completed between observation/call.

    def stop(self) -> None:
        self._stopped.set()

        def stop() -> None:
            if self._transfer is not None:
                self._transfer.stop(locked=True)
            if self._code is not None and not self._code.done():
                self._code.cancel()

        self._schedule(stop)

    def post(self, event: Event) -> None:
        def post() -> None:
            if not self._stopped.is_set() and self._transfer is not None:
                self._transfer.post(event)

        self._schedule(post)

    def submit_code(self, code: bytearray) -> None:
        # GUI validates first; validate again at this thread boundary.
        if len(code) != 8 or any(value < 48 or value > 57 for value in code):
            code[:] = b"\0" * len(code)
            return
        # Thread owns a copy; caller always clears its own buffer.
        copied = bytearray(code)
        with self._code_lock:
            if self._pending_code is not None:
                copied[:] = b"\0" * len(copied)
                return
            self._pending_code = copied

        def deliver() -> None:
            with self._code_lock:
                self._pending_code = None
            if self._stopped.is_set() or self._code is None or self._code.done():
                copied[:] = b"\0" * len(copied)
            else:
                self._code.set_result(copied)

        loop = self._loop
        if loop is None or loop.is_closed():
            copied[:] = b"\0" * len(copied)
            with self._code_lock:
                self._pending_code = None
            return
        try:
            loop.call_soon_threadsafe(deliver)
        except RuntimeError:
            copied[:] = b"\0" * len(copied)
            with self._code_lock:
                self._pending_code = None

    async def _request_code(self, prompt: CodePrompt) -> bytearray:
        if self._stopped.is_set():
            raise asyncio.CancelledError
        future: asyncio.Future[bytearray] = asyncio.get_running_loop().create_future()
        self._code = future
        self.prompted.emit()
        try:
            async with asyncio.timeout_at(prompt.deadline):
                return await future
        except BaseException:
            if future.done() and not future.cancelled():
                value = future.result()
                value[:] = b"\0" * len(value)
            raise
        finally:
            if self._stopped.is_set() and future.done() and not future.cancelled():
                value = future.result()
                value[:] = b"\0" * len(value)
            self._code = None
            self.prompt_closed.emit()

    async def _run_transfer(self) -> None:
        self._loop = asyncio.get_running_loop()
        # This synchronous load is on our worker thread, never the Qt thread.
        library = self._loader()
        if self._stopped.is_set():
            return
        assert self._offer is not None
        self._transfer = Transfer(
            self._address,
            self._offer,
            library=library,
            request_code=self._request_code,
            changed=self.changed.emit,
            advertise=self._advertise,
        )
        self._offer = None
        if self._stopped.is_set():
            self._transfer.stop(locked=True)
        await self._transfer.run()

    def run(self) -> None:
        try:
            asyncio.run(self._run_transfer())
        except asyncio.CancelledError:
            pass
        except Exception:
            if not self._stopped.is_set():
                self.unavailable.emit()
        finally:
            with self._code_lock:
                if self._pending_code is not None:
                    self._pending_code[:] = b"\0" * len(self._pending_code)
                    self._pending_code = None
            self._loop = None
            self._transfer = None
            self._offer = None
