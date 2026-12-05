"""Convert the maintainer-supplied PNG to Windows ICO without redesigning it."""

import struct
from pathlib import Path

from PySide6.QtCore import QBuffer, QIODevice, Qt
from PySide6.QtGui import QImage, QPainter
from PySide6.QtWidgets import QApplication


def main() -> None:
    app = QApplication.instance() or QApplication([])
    root = Path(__file__).resolve().parents[1] / "src/desktop_2fa/app/resources"
    source = QImage(str(root / "desktop2fa.png"))
    if source.isNull():
        raise ValueError("Invalid approved icon source")
    images = []
    for size in (16, 20, 24, 32, 40, 48, 64, 128, 256):
        image = QImage(size, size, QImage.Format.Format_ARGB32)
        image.fill(Qt.GlobalColor.transparent)
        painter = QPainter(image)
        scaled = source.scaled(
            size,
            size,
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation,
        )
        painter.drawImage(
            (size - scaled.width()) // 2, (size - scaled.height()) // 2, scaled
        )
        painter.end()
        buffer = QBuffer()
        buffer.open(QIODevice.OpenModeFlag.WriteOnly)
        if not image.save(buffer, "PNG"):
            raise ValueError("Icon encoding failed")
        images.append((size, bytes(buffer.data())))
    offset = 6 + 16 * len(images)
    entries = []
    for size, data in images:
        edge = size if size < 256 else 0
        entries.append(
            struct.pack("<BBBBHHII", edge, edge, 0, 0, 1, 32, len(data), offset)
        )
        offset += len(data)
    (root / "desktop2fa.ico").write_bytes(
        struct.pack("<HHH", 0, 1, len(images))
        + b"".join(entries)
        + b"".join(data for _, data in images)
    )
    app.processEvents()


if __name__ == "__main__":
    main()
