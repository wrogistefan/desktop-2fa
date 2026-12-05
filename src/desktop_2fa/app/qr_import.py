"""Bounded offline QR decoding and an explicitly confirmed, non-secret preview."""

import stat
from pathlib import Path

from PySide6.QtCore import QBuffer, QIODevice, Qt, QThread, Signal
from PySide6.QtGui import QImage, QImageReader
from PySide6.QtWidgets import QLabel, QLineEdit, QProgressBar, QVBoxLayout, QWidget

from desktop_2fa.entry_service import ParsedOtpauth, parse_otpauth_url

from .window import NavigationButton, text

MAX_FILE_BYTES = 16 * 1024 * 1024
MAX_PIXELS = 16_000_000
MAX_EDGE = 8192
IMAGE_ERROR = "Choose a valid PNG or JPEG image."
SIZE_ERROR = "Image too large. Use an image up to 16 MB, 16 million pixels and 8192 pixels per side."
INVALID_QR = "This QR code does not contain supported TOTP account data."


class QrInputError(ValueError):
    """Only fixed messages may cross the worker/UI boundary."""


def check_size(width: int, height: int) -> None:
    if width <= 0 or height <= 0:
        raise QrInputError(IMAGE_ERROR)
    if max(width, height) > MAX_EDGE or width * height > MAX_PIXELS:
        raise QrInputError(SIZE_ERROR)


def read_image(path: Path) -> QImage:
    # Refuse non-regular inputs before opening; bound the actual read as well.
    info = path.lstat()
    if not stat.S_ISREG(info.st_mode):
        raise QrInputError(IMAGE_ERROR)
    if info.st_size > MAX_FILE_BYTES:
        raise QrInputError(SIZE_ERROR)
    with path.open("rb") as stream:
        data = stream.read(MAX_FILE_BYTES + 1)
    if len(data) > MAX_FILE_BYTES:
        raise QrInputError(SIZE_ERROR)
    buffer = QBuffer()
    buffer.setData(data)
    buffer.open(QIODevice.OpenModeFlag.ReadOnly)
    reader = QImageReader(buffer)
    if bytes(reader.format().data()).lower() not in (b"png", b"jpeg", b"jpg"):
        raise QrInputError(IMAGE_ERROR)
    size = reader.size()
    check_size(size.width(), size.height())
    image = reader.read()
    if image.isNull():
        raise QrInputError(IMAGE_ERROR)
    check_size(image.width(), image.height())
    return image


def decode_image(image: QImage) -> ParsedOtpauth:
    import zxingcpp

    check_size(image.width(), image.height())
    codes = zxingcpp.read_barcodes(
        image,
        formats=zxingcpp.BarcodeFormats(zxingcpp.BarcodeFormat.QRCode),
        text_mode=zxingcpp.TextMode.Plain,
    )
    if not codes:
        raise QrInputError("No readable QR code found. Try a clearer image.")
    if len(codes) != 1:
        raise QrInputError("Several QR codes found. Crop the image to one account.")
    try:
        # Decode raw bytes strictly, never HRI text that could alter provisioning.
        return parse_otpauth_url(codes[0].bytes.decode("utf-8"))
    except (ValueError, UnicodeError):
        raise QrInputError(INVALID_QR) from None


class _QrWork(QThread):
    def __init__(self, owner: QWidget, source: Path | QImage, generation: int):
        super().__init__(owner)
        self.source: Path | QImage | None = source
        self.generation = generation
        self.result: ParsedOtpauth | None = None
        self.error = ""

    def run(self) -> None:
        try:
            source = self.source
            if source is None:
                return
            image = read_image(source) if isinstance(source, Path) else source
            self.result = decode_image(image)
        except QrInputError as error:
            self.error = str(error)
        except Exception:
            # Native/plugin/I/O failures must not expose paths, QR data or errors.
            self.error = "Could not read the image. Choose another image and try again."
        finally:
            self.source = None


class QrImportForm(QWidget):
    file_requested = Signal()
    paste_requested = Signal()
    save_requested = Signal()
    cancelled = Signal()
    ready_to_close = Signal()

    def __init__(self) -> None:
        super().__init__()
        self.entry: ParsedOtpauth | None = None
        self.error_source = ""
        self._generation = 0
        self._worker: _QrWork | None = None
        self._closing = False
        self._saving = False
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(12)
        self.choose, self.paste = NavigationButton(), NavigationButton()
        self.choose.clicked.connect(self.file_requested.emit)
        self.paste.clicked.connect(self.paste_requested.emit)
        layout.addWidget(self.choose)
        layout.addWidget(self.paste)
        self.preview = QWidget()
        fields = QVBoxLayout(self.preview)
        fields.setContentsMargins(0, 0, 0, 0)
        self.issuer, self.name, self.password = QLineEdit(), QLineEdit(), QLineEdit()
        self.password.setEchoMode(QLineEdit.EchoMode.Password)
        self.labels: list[tuple[QLabel, str]] = []
        for control, source in ((self.issuer, "Service"), (self.name, "Account name")):
            label = QLabel()
            label.setBuddy(control)
            self.labels.append((label, source))
            fields.addWidget(label)
            fields.addWidget(control)
        self.parameters = QLabel()
        self.parameters.setTextFormat(Qt.TextFormat.PlainText)
        self.parameters.setWordWrap(True)
        fields.addWidget(self.parameters)
        label = QLabel()
        label.setBuddy(self.password)
        self.labels.append((label, "Vault password to confirm saving"))
        fields.addWidget(label)
        fields.addWidget(self.password)
        layout.addWidget(self.preview)
        self.error = QLabel()
        self.error.setTextFormat(Qt.TextFormat.PlainText)
        self.error.setWordWrap(True)
        layout.addWidget(self.error)
        self.progress = QProgressBar()
        self.progress.setRange(0, 0)
        layout.addWidget(self.progress)
        self.save, self.cancel = NavigationButton(), NavigationButton()
        self.save.setObjectName("primaryAction")
        self.save.clicked.connect(self.save_requested.emit)
        self.password.returnPressed.connect(self.save_requested.emit)
        self.cancel.clicked.connect(self.cancelled.emit)
        layout.addWidget(self.save)
        layout.addWidget(self.cancel)
        layout.addStretch()
        self.retranslate()

    @property
    def decoding(self) -> bool:
        return self._worker is not None

    def reset(self) -> None:
        self._generation += 1
        self.entry = None
        self.issuer.clear()
        self.name.clear()
        self.password.clear()
        self.error_source = ""
        self.retranslate()

    def start(self, source: Path | QImage) -> None:
        if self.decoding or self._closing or self._saving:
            return
        self.reset()
        worker = _QrWork(self, source, self._generation)
        self._worker = worker
        worker.finished.connect(self._finished)
        try:
            worker.start()
        except Exception:
            self._worker = None
            worker.source = None
            worker.deleteLater()
            self.error_source = (
                "Could not read the image. Choose another image and try again."
            )
        self.retranslate()

    def _finished(self) -> None:
        worker = self._worker
        if worker is None:
            return
        self._worker = None
        if worker.generation == self._generation and not self._closing:
            self.entry, self.error_source = worker.result, worker.error
            if self.entry is not None:
                for control, value in (
                    (self.issuer, self.entry["issuer"]),
                    (self.name, self.entry["label"]),
                ):
                    control.setMaxLength(max(32767, len(value)))
                    control.setText(value)
        worker.result = None
        worker.deleteLater()
        self.retranslate()
        if self.entry is not None:
            self.issuer.setFocus()
        if self._closing:
            self.ready_to_close.emit()

    def prepared(self) -> ParsedOtpauth:
        if self.entry is None or self.decoding or self._closing:
            raise ValueError("Choose a QR image first.")
        if not self.issuer.text().strip() or not self.name.text().strip():
            raise ValueError("Enter a service and account name.")
        return {
            **self.entry,
            "issuer": self.issuer.text().strip(),
            "label": self.name.text().strip(),
        }

    def set_saving(self, saving: bool) -> None:
        self._saving = saving
        self.retranslate()

    def shutdown(self) -> bool:
        self._closing = True
        self.reset()
        return not self.decoding

    def retranslate(self) -> None:
        self.choose.setText(text("Choose image"))
        self.paste.setText(text("Paste image"))
        self.save.setText(text("Add account"))
        self.cancel.setText(text("Cancel"))
        for label, source in self.labels:
            label.setText(text(source))
        self.error.setText(text(self.error_source) if self.error_source else "")
        parameters = ""
        if self.entry is not None:
            parameters = text("Algorithm: %1 · Digits: %2 · Period: %3 s")
            for index, value in enumerate(
                (self.entry["algorithm"], self.entry["digits"], self.entry["period"]), 1
            ):
                parameters = parameters.replace(f"%{index}", str(value))
        self.parameters.setText(parameters)
        self.preview.setVisible(self.entry is not None)
        self.preview.setEnabled(not self._saving and not self._closing)
        self.save.setVisible(self.entry is not None)
        self.save.setEnabled(
            not self._saving and not self.decoding and not self._closing
        )
        for button in (self.choose, self.paste):
            button.setEnabled(
                not self.decoding and not self._saving and not self._closing
            )
        self.cancel.setEnabled(not self._saving and not self._closing)
        self.progress.setVisible(self.decoding or self._saving)
        self.progress.setAccessibleName(text("Working…"))
