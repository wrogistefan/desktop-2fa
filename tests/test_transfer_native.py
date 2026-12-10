"""Synthetic C-ABI doubles test ownership, not cryptographic interoperability."""

from pathlib import Path
from types import SimpleNamespace

import pytest
from cffi import FFI

from desktop_2fa.transfer.native import (
    CHUNK,
    NativeChannel,
    NativeDisconnected,
    NativeError,
    NativeLibrary,
)


class Core:
    def __init__(self, ffi):
        self.ffi = ffi
        self.calls = []
        self.writes = []
        self.results = {}

    def __getattr__(self, name):
        def call(*args):
            self.calls.append((name, args))
            if name in self.results:
                result = self.results[name]
                if isinstance(result, BaseException):
                    raise result
                return result
            if name == "d2fa_create":
                assert args[0] == 1
                assert bytes(self.ffi.buffer(args[5], 8)) == b"00123456"
                return 7
            if name == "d2fa_message":
                self.ffi.buffer(args[1], 32)[:] = b"m" * 32
                return 32
            if name in ("d2fa_tls_drain", "d2fa_tls_read"):
                return 0
            if name == "d2fa_tls_feed":
                return args[2]
            if name == "d2fa_tls_write":
                self.writes.append((args[1], args[2]))
                return args[2]
            return 1

        return call


@pytest.fixture
def owner():
    ffi = FFI()
    core = Core(ffi)
    library = SimpleNamespace(_ffi=ffi, _lib=core)
    code = bytearray(b"00123456")
    channel = NativeChannel(library, b"s" * 16, b"w" * 16, code)
    assert code == b"\0" * 8
    yield channel, core
    channel.close()


def authenticate(channel):
    assert channel.message() == b"m" * 32
    channel.finish(b"p" * 32)
    channel.start_tls()
    assert channel.step()


def test_no_application_io_until_full_tls(owner):
    channel, core = owner
    for action in (lambda: channel.write(b"synthetic"), channel.read):
        with pytest.raises(NativeError, match="state"):
            action()
    channel.finish(b"p" * 32)
    channel.start_tls()
    core.results["d2fa_tls_step"] = 0
    assert not channel.step()
    with pytest.raises(NativeError, match="state"):
        channel.write(b"synthetic")
    assert not any(name == "d2fa_tls_write" for name, _ in core.calls)
    core.results["d2fa_tls_step"] = 1
    assert channel.step()
    assert channel.write(b"synthetic") == 9


def test_pending_write_retains_exact_c_buffer_and_cleans_it(owner):
    channel, core = owner
    authenticate(channel)
    core.results["d2fa_tls_write"] = 0
    assert channel.write(b"synthetic") == 0
    first = core.calls[-1][1][1]
    assert bytes(core.ffi.buffer(first, 9)) == b"synthetic"
    for action in (lambda: channel.write(b"changed"), channel.read):
        with pytest.raises(NativeError, match="pending"):
            action()
    assert channel.drain() == b""
    assert channel.retry_write() == 0
    assert core.calls[-1][1][1] is first
    core.results["d2fa_tls_write"] = 9
    assert channel.retry_write() == 9
    assert bytes(core.ffi.buffer(first, 9)) == b"\0" * 9


def test_reconnect_requires_new_full_tls(owner):
    channel, core = owner
    authenticate(channel)
    channel.disconnect()
    with pytest.raises(NativeDisconnected):
        channel.read()
    channel.start_tls()
    assert channel.step()
    assert channel.write(b"synthetic") == 9
    assert sum(name == "d2fa_finish" for name, _ in core.calls) == 1


@pytest.mark.parametrize("operation", ["read", "write"])
def test_authenticated_channel_end_requires_native_retention_and_new_tls(
    owner, operation
):
    channel, core = owner
    authenticate(channel)
    core.results["d2fa_tls_" + operation] = -1
    if operation == "write":
        core.results["d2fa_tls_write"] = 0
        channel.write(b"synthetic")
        pending = channel._pending
        core.results["d2fa_tls_write"] = -1
        action = channel.retry_write
    else:
        pending = None
        action = channel.read
    with pytest.raises(NativeDisconnected) as error:
        action()
    assert error.value.__context__ is None
    assert channel._state == "disconnected" and channel._handle != 0
    assert not any(name == "d2fa_close" for name, _ in core.calls)
    if pending is not None:
        assert bytes(core.ffi.buffer(pending, 9)) == bytes(9)
    for action in (channel.read, channel.drain, lambda: channel.write(b"synthetic")):
        with pytest.raises(NativeDisconnected):
            action()
    channel.disconnect()  # Controller cleanup must not destroy the retained owner.
    assert sum(name == "d2fa_disconnect" for name, _ in core.calls) == 1
    channel.start_tls()
    with pytest.raises(NativeError, match="state"):
        channel.write(b"synthetic")
    assert channel.step()
    assert sum(name == "d2fa_finish" for name, _ in core.calls) == 1


@pytest.mark.parametrize("result", [-1, 0, 2, RuntimeError("SYNTHETIC_PRIVATE_VALUE")])
def test_failed_retention_is_terminal(owner, result):
    channel, core = owner
    authenticate(channel)
    core.results["d2fa_tls_read"] = -1
    core.results["d2fa_disconnect"] = result
    with pytest.raises(NativeError) as error:
        channel.read()
    assert not isinstance(error.value, NativeDisconnected)
    assert error.value.__context__ is None
    assert channel._state == "closed"
    assert sum(name == "d2fa_close" for name, _ in core.calls) == 1


def test_ffi_exception_never_probes_for_recoverable_disconnect(owner):
    channel, core = owner
    authenticate(channel)
    core.results["d2fa_tls_read"] = RuntimeError("SYNTHETIC_PRIVATE_VALUE")
    with pytest.raises(NativeError) as error:
        channel.read()
    assert not isinstance(error.value, NativeDisconnected)
    assert error.value.__context__ is None
    assert not any(name == "d2fa_disconnect" for name, _ in core.calls)
    assert channel._state == "closed"


@pytest.mark.parametrize("result", [-1, 2, RuntimeError("SYNTHETIC_PRIVATE_VALUE")])
def test_native_failure_is_terminal_and_redacted(owner, result):
    channel, core = owner
    channel.finish(b"p" * 32)
    channel.start_tls()
    core.results["d2fa_tls_step"] = result
    with pytest.raises(NativeError) as error:
        channel.step()
    assert error.value.__context__ is None
    assert "PRIVATE" not in str(error.value)
    channel.close()
    assert sum(name == "d2fa_close" for name, _ in core.calls) == 1
    with pytest.raises(NativeError, match="state"):
        channel.step()


@pytest.mark.parametrize("data", [b"", b"x" * (CHUNK + 1), bytearray(b"x")])
def test_bounded_input_rejected_before_native_call(owner, data):
    channel, core = owner
    authenticate(channel)
    count = len(core.calls)
    for method in (channel.feed, channel.write):
        with pytest.raises(NativeError, match="input"):
            method(data)
    assert len(core.calls) == count


@pytest.mark.parametrize("operation", ["d2fa_tls_read", "d2fa_tls_drain"])
def test_oversized_native_output_closes_handle(owner, operation):
    channel, core = owner
    authenticate(channel)
    core.results[operation] = CHUNK + 1
    with pytest.raises(NativeError):
        getattr(channel, "read" if operation.endswith("read") else "drain")()
    assert core.calls[-1][0] == "d2fa_close"


def test_context_cleanup_on_cancellation(owner):
    channel, core = owner
    with pytest.raises(KeyboardInterrupt):
        with channel:
            raise KeyboardInterrupt
    assert core.calls[-1][0] == "d2fa_close"
    assert repr(channel) == "NativeChannel(redacted)"


@pytest.mark.parametrize(
    "code", [b"00123456", bytearray(b"123"), bytearray(b"1234567x")]
)
def test_invalid_code_never_creates_handle(code):
    ffi = FFI()
    core = Core(ffi)
    with pytest.raises(NativeError, match="input"):
        NativeChannel(SimpleNamespace(_ffi=ffi, _lib=core), b"s" * 16, b"w" * 16, code)
    assert not core.calls
    if isinstance(code, bytearray):
        assert not any(code)


def test_missing_library_is_explicit_and_safe(tmp_path):
    for path in (Path("relative.dll"), tmp_path / "missing.dll"):
        with pytest.raises(NativeError, match="unavailable"):
            NativeLibrary(path)


def test_invalid_library_does_not_retain_loader_exception(tmp_path):
    path = tmp_path / "synthetic.dll"
    path.write_bytes(b"synthetic non-library")
    with pytest.raises(NativeError) as error:
        NativeLibrary(path)
    assert error.value.__context__ is None
    assert str(tmp_path) not in str(error.value)


def test_failed_create_clears_code_and_provider_context():
    ffi = FFI()
    core = Core(ffi)
    core.results["d2fa_create"] = RuntimeError("SYNTHETIC_PRIVATE_VALUE")
    code = bytearray(b"00123456")
    with pytest.raises(NativeError) as error:
        NativeChannel(SimpleNamespace(_ffi=ffi, _lib=core), b"s" * 16, b"w" * 16, code)
    assert not any(code)
    assert error.value.__context__ is None
    buffer = core.calls[0][1][5]
    assert bytes(ffi.buffer(buffer, 8)) == b"\0" * 8


def test_allocation_failure_closes_authenticated_owner(owner):
    channel, core = owner
    authenticate(channel)

    class AllocationFailure:
        def new(self, *args):
            raise MemoryError("SYNTHETIC_PRIVATE_VALUE")

    channel._ffi = AllocationFailure()
    with pytest.raises(NativeError) as error:
        channel.read()
    assert error.value.__context__ is None
    assert core.calls[-1][0] == "d2fa_close"


def test_close_clears_pending_write(owner):
    channel, core = owner
    authenticate(channel)
    core.results["d2fa_tls_write"] = 0
    channel.write(b"synthetic")
    buffer = core.calls[-1][1][1]
    channel.close()
    assert bytes(core.ffi.buffer(buffer, 9)) == b"\0" * 9


def test_cleanup_failure_still_releases_native_handle(owner):
    channel, core = owner
    authenticate(channel)
    core.results["d2fa_tls_write"] = 0
    channel.write(b"synthetic")

    class CleanupFailure:
        def buffer(self, *args):
            raise MemoryError("SYNTHETIC_PRIVATE_VALUE")

    channel._ffi = CleanupFailure()
    channel.close()
    assert core.calls[-1][0] == "d2fa_close"
    assert channel._pending is None


def test_filesystem_error_is_redacted(tmp_path, monkeypatch):
    def fail(path):
        raise PermissionError("SYNTHETIC_PRIVATE_VALUE")

    monkeypatch.setattr(Path, "is_file", fail)
    with pytest.raises(NativeError) as error:
        NativeLibrary(tmp_path / "native.dll")
    assert error.value.__context__ is None
    assert "PRIVATE" not in str(error.value)


def test_partial_symbol_load_unloads_library(tmp_path, monkeypatch):
    import cffi

    class MissingSymbol:
        def __getattr__(self, name):
            raise AttributeError("SYNTHETIC_PRIVATE_VALUE")

    class Loader:
        def __init__(self):
            self.loaded = MissingSymbol()
            self.closed = []

        def cdef(self, declarations):
            pass

        def dlopen(self, path):
            return self.loaded

        def dlclose(self, loaded):
            self.closed.append(loaded)

    loader = Loader()
    monkeypatch.setattr(cffi, "FFI", lambda: loader)
    path = tmp_path / "synthetic.dll"
    path.write_bytes(b"synthetic")
    with pytest.raises(NativeError) as error:
        NativeLibrary(path)
    assert loader.closed == [loader.loaded]
    assert error.value.__context__ is None


@pytest.mark.parametrize("interrupt", [KeyboardInterrupt(), SystemExit()])
def test_native_call_interrupt_propagates_and_context_closes(owner, interrupt):
    channel, core = owner
    core.results["d2fa_message"] = interrupt
    with pytest.raises(type(interrupt)):
        with channel:
            channel.message()
    assert core.calls[-1][0] == "d2fa_close"
