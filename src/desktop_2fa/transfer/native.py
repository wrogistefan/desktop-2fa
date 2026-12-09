"""Explicit, experimental CFFI boundary; never loaded during normal app startup.

The caller owns deadlines, socket I/O and cancellation and must close this owner
on every terminal path. Calls are serialized, but may block: use a worker in UI
code. No account, socket, discovery or session policy belongs in this module.
"""

from __future__ import annotations

from pathlib import Path
from threading import RLock
from types import TracebackType
from typing import Any

CHUNK = 16384
_CDEF = """
typedef unsigned long long uint64_t;
uint64_t d2fa_create(int, const unsigned char *, size_t,
    const unsigned char *, size_t, const unsigned char *, size_t);
int d2fa_message(uint64_t, unsigned char *, size_t);
int d2fa_finish(uint64_t, const unsigned char *, size_t);
int d2fa_tls_start(uint64_t);
int d2fa_tls_step(uint64_t);
int d2fa_tls_feed(uint64_t, const unsigned char *, size_t);
int d2fa_tls_drain(uint64_t, unsigned char *, size_t);
int d2fa_tls_write(uint64_t, const unsigned char *, size_t);
int d2fa_tls_read(uint64_t, unsigned char *, size_t);
int d2fa_disconnect(uint64_t);
void d2fa_close(uint64_t);
"""


class NativeError(Exception):
    """Static error only: never include native exception text or input data."""


class NativeDisconnected(NativeError):
    """Authenticated channel ended; native disconnect retained its credential."""


class NativeLibrary:
    """An explicitly selected trusted binary, with no search/download/build fallback.

    Loading a native library executes code. The caller must select a verified
    packaged artifact; this is not a facility for opening peer-provided paths.
    """

    def __init__(self, path: Path) -> None:
        failed = False
        loaded: Any = None
        try:
            if not path.is_absolute() or not path.is_file():
                raise ValueError
            from cffi import FFI

            self._ffi: Any = FFI()
            self._ffi.cdef(_CDEF)
            self._lib: Any = self._ffi.dlopen(str(path))
            loaded = self._lib
            # Resolve every production entry point before creating any handle.
            for name in (
                "create",
                "message",
                "finish",
                "tls_start",
                "tls_step",
                "tls_feed",
                "tls_drain",
                "tls_write",
                "tls_read",
                "disconnect",
                "close",
            ):
                getattr(self._lib, "d2fa_" + name)
        except Exception:
            failed = True
        if failed:
            if loaded is not None:
                try:
                    self._ffi.dlclose(loaded)
                except Exception:
                    pass
            raise NativeError("Native transfer library unavailable")

    def desktop(self, sid: bytes, wid: bytes, code: bytearray) -> NativeChannel:
        """Consume an eight-digit ASCII code; overwrite the supplied mutable copy."""
        return NativeChannel(self, sid, wid, code)


class NativeChannel:
    """Single handle owner: Desktop Bob / TLS server only.

    PAKE finish does not authenticate. Only a successful native TLS step opens
    application I/O. Empty read/drain means more I/O is needed, never socket EOF.
    After write returns zero, retry_write retains the identical C buffer until
    consumption completes. Drain TLS output between writes to avoid queue limits.
    """

    def __init__(
        self, library: NativeLibrary, sid: bytes, wid: bytes, code: bytearray
    ) -> None:
        self._library = library  # Keep dlopen and FFI alive longer than the handle.
        self._ffi = library._ffi
        self._lib = library._lib
        self._lock = RLock()
        self._handle = 0
        self._state = "closed"
        self._pending: Any = None
        self._pending_size = 0
        valid = (
            type(sid) is bytes
            and len(sid) == 16
            and type(wid) is bytes
            and len(wid) == 16
            and type(code) is bytearray
            and len(code) == 8
            and all(48 <= digit <= 57 for digit in code)
        )
        if not valid:
            if type(code) is bytearray:
                code[:] = b"\0" * len(code)
            raise NativeError("Invalid native transfer input")
        buffer = None
        failed = False
        try:
            buffer = self._ffi.new("unsigned char[]", 8)
            self._ffi.buffer(buffer, 8)[:] = code
            self._handle = int(self._lib.d2fa_create(1, sid, 16, wid, 16, buffer, 8))
        except Exception:
            failed = True
        finally:
            code[:] = b"\0" * len(code)
            if buffer is not None:
                self._ffi.buffer(buffer, 8)[:] = b"\0" * 8
        if failed or not 0 < self._handle <= (1 << 63) - 1:
            self.close()
            raise NativeError("Native transfer initialization failed")
        self._state = "pake"

    def __repr__(self) -> str:
        return "NativeChannel(redacted)"

    def __enter__(self) -> NativeChannel:
        with self._lock:
            if not self._handle:
                raise NativeError("Invalid native transfer state")
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        self.close()

    def _clear_pending(self) -> None:
        pending, self._pending = self._pending, None
        size, self._pending_size = self._pending_size, 0
        if pending is not None:
            self._ffi.buffer(pending, size)[:] = b"\0" * size

    def close(self) -> None:
        with self._lock:
            handle, self._handle = self._handle, 0
            self._state = "closed"
            try:
                self._clear_pending()
            except Exception:
                pass  # Cleanup allocation failure must not prevent native close.
            if handle:
                try:
                    self._lib.d2fa_close(handle)
                except Exception:
                    pass  # ABI close is void/idempotent; never retry a freed handle.

    def _fail(self) -> None:
        self.close()
        raise NativeError("Native transfer operation failed")

    def _require(self, *states: str) -> None:
        if self._state not in states:
            if self._state == "disconnected":
                raise NativeDisconnected("Native transfer channel disconnected")
            raise NativeError("Invalid native transfer state")

    def _call(self, name: str, *args: Any) -> int:
        result = -1
        returned = False
        try:
            result = int(getattr(self._lib, "d2fa_" + name)(self._handle, *args))
            returned = True
        except Exception:
            pass
        if result < 0:
            # Only actual negative authenticated read/write results may mean
            # close_notify. A successful native disconnect is authoritative:
            # fatal core errors have already invalidated the context and fail it.
            if (
                returned
                and result == -1
                and self._state == "authenticated"
                and name in {"tls_read", "tls_write"}
            ):
                retained = False
                try:
                    retained = int(self._lib.d2fa_disconnect(self._handle)) == 1
                except Exception:
                    pass
                if retained:
                    self._clear_pending()
                    self._state = "disconnected"
                    raise NativeDisconnected("Native transfer channel disconnected")
            self._fail()
        return result

    def _output(self, name: str, capacity: int) -> bytes:
        out = self._allocate(capacity)
        try:
            count = self._call(name, out, capacity)
            if count > capacity:
                self._fail()
            return bytes(self._ffi.buffer(out, count))
        finally:
            self._ffi.buffer(out, capacity)[:] = b"\0" * capacity

    def _allocate(self, capacity: int) -> Any:
        out = None
        try:
            out = self._ffi.new("unsigned char[]", capacity)
        except Exception:
            pass
        if out is None:
            self._fail()
        return out

    def message(self) -> bytes:
        with self._lock:
            self._require("pake")
            result = self._output("message", 32)
            if len(result) != 32:
                self._fail()
            return result

    def finish(self, peer: bytes) -> None:
        with self._lock:
            self._require("pake")
            if type(peer) is not bytes or len(peer) != 32:
                raise NativeError("Invalid native transfer input")
            if self._call("finish", peer, 32) != 1:
                self._fail()
            self._state = "credential"

    def start_tls(self) -> None:
        with self._lock:
            self._require("credential", "disconnected")
            if self._call("tls_start") != 1:
                self._fail()
            self._state = "handshake"

    def step(self) -> bool:
        with self._lock:
            self._require("handshake")
            result = self._call("tls_step")
            if result not in (0, 1):
                self._fail()
            if result == 1:
                self._state = "authenticated"
            return result == 1

    def feed(self, ciphertext: bytes) -> None:
        with self._lock:
            self._require("handshake", "authenticated")
            self._validate_chunk(ciphertext)
            if self._call("tls_feed", ciphertext, len(ciphertext)) != len(ciphertext):
                self._fail()

    def drain(self) -> bytes:
        with self._lock:
            self._require("handshake", "authenticated")
            return self._output("tls_drain", CHUNK)

    @staticmethod
    def _validate_chunk(data: bytes) -> None:
        if type(data) is not bytes or not 1 <= len(data) <= CHUNK:
            raise NativeError("Invalid native transfer input")

    def write(self, plaintext: bytes) -> int:
        with self._lock:
            self._require("authenticated")
            if self._pending is not None:
                raise NativeError("Native transfer write pending")
            self._validate_chunk(plaintext)
            self._pending = self._allocate(len(plaintext))
            self._pending_size = len(plaintext)
            self._ffi.buffer(self._pending, self._pending_size)[:] = plaintext
            return self.retry_write()

    def retry_write(self) -> int:
        with self._lock:
            self._require("authenticated")
            if self._pending is None:
                raise NativeError("No native transfer write pending")
            count = self._call("tls_write", self._pending, self._pending_size)
            if count not in (0, self._pending_size):
                self._fail()
            if count:
                self._clear_pending()
            return count

    def read(self) -> bytes:
        with self._lock:
            self._require("authenticated")
            if self._pending is not None:
                raise NativeError("Native transfer write pending")
            return self._output("tls_read", CHUNK)

    def disconnect(self) -> None:
        with self._lock:
            self._require("authenticated", "disconnected")
            if self._state == "disconnected":
                return  # The close_notify path already disconnected natively.
            if self._call("disconnect") != 1:
                self._fail()
            self._clear_pending()
            self._state = "disconnected"
