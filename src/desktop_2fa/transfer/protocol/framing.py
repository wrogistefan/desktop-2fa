"""Exact bounded framing with injected I/O. Socket/TLS ownership is separate."""

import math
import time
from collections.abc import Callable

from .codec import MAX_FRAME


class FrameError(ValueError):
    def __init__(self) -> None:
        super().__init__("Transfer frame failed")


def _limit(limit: int) -> None:
    if type(limit) is not int or not 1 <= limit <= MAX_FRAME:
        raise FrameError()


def frame(payload: bytes, *, limit: int = MAX_FRAME) -> bytes:
    _limit(limit)
    if not 1 <= len(payload) <= limit:
        raise FrameError()
    return len(payload).to_bytes(4, "big") + payload


def read_frame(
    read: Callable[[int, float], bytes],
    *,
    deadline: float,
    now: Callable[[], float] = time.monotonic,
    limit: int = MAX_FRAME,
) -> bytes:
    """read(count, remaining_seconds) must enforce timeout and never read ahead.

    This helper cannot interrupt a blocked callback; the socket owner must apply
    its timeout. Return only this frame, preserving following frames/TLS bytes.
    """
    _limit(limit)
    if not math.isfinite(deadline):
        raise FrameError()

    def exact(count: int) -> bytes:
        buffer = bytearray()
        try:
            while len(buffer) < count:
                remaining = deadline - now()
                if remaining <= 0:
                    break
                part = read(count - len(buffer), remaining)
                if not isinstance(part, bytes) or not 1 <= len(part) <= count - len(
                    buffer
                ):
                    break
                buffer.extend(part)
            if len(buffer) == count and now() < deadline:
                return bytes(buffer)
        except Exception:
            # Do not retain a provider exception containing input or a path.
            pass
        finally:
            buffer[:] = b"\0" * len(buffer)
        raise FrameError()

    prefix = exact(4)
    count = int.from_bytes(prefix, "big")
    if not 1 <= count <= limit:
        raise FrameError()
    return exact(count)
