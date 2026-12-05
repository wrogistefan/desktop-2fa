"""Offline QR tests use only synthetic provisioning and temporary vaults."""

import struct
import threading
import zlib

import pytest

pytest.importorskip("PySide6.QtWidgets")
pytest.importorskip("zxingcpp")
import zxingcpp
from PySide6.QtCore import Qt
from PySide6.QtGui import QImage, QPainter
from PySide6.QtWidgets import QApplication, QFileDialog, QLineEdit

from desktop_2fa.app import qr_import
from desktop_2fa.app.qr_import import (
    IMAGE_ERROR,
    INVALID_QR,
    SIZE_ERROR,
    QrInputError,
    check_size,
    decode_image,
    read_image,
)
from desktop_2fa.vault import Vault
from desktop_2fa.vault.vault import VaultIOError
from tests.test_gui_add_account import PASSWORD, SECRET, wait_until
from tests.test_gui_add_account import form as form

URI = f"otpauth://totp/Synthetic:qr-account?secret={SECRET}&issuer=Synthetic&algorithm=SHA512&digits=8&period=45"


def image_for(value=URI):
    data = zxingcpp.create_barcode(value, zxingcpp.BarcodeFormat.QRCode).to_image(
        scale=5
    )
    view = memoryview(data)
    height, width = view.shape
    return QImage(
        bytes(view), width, height, width, QImage.Format.Format_Grayscale8
    ).copy()


def test_qr_thread_start_failure_releases_source_and_allows_retry(
    form, monkeypatch, capsys
):
    window, _, _, _ = form
    window.show_qr_form()
    panel = window.qr_form
    original_start = qr_import._QrWork.start
    failed = []

    def fail_start(worker):
        failed.append(worker)
        raise RuntimeError("SYNTHETIC private image diagnostic")

    monkeypatch.setattr(qr_import._QrWork, "start", fail_start)
    panel.start(image_for())
    assert not panel.decoding and panel.entry is None
    assert failed[0].source is None
    assert (
        panel.error_source
        == "Could not read the image. Choose another image and try again."
    )
    assert "SYNTHETIC private" not in str(capsys.readouterr())
    monkeypatch.setattr(qr_import._QrWork, "start", original_start)
    panel.start(image_for())
    wait_until(lambda: not panel.decoding)
    assert panel.entry is not None


def test_clipboard_read_failure_preserves_vault_and_allows_retry(
    form, monkeypatch, capsys
):
    window, path, _, _ = form
    before = path.read_bytes()
    window.show_qr_form()

    class BrokenClipboard:
        def image(self):
            raise RuntimeError("SYNTHETIC private clipboard diagnostic")

    clipboard = QApplication.clipboard()
    with monkeypatch.context() as patch:
        patch.setattr(
            QApplication, "clipboard", staticmethod(lambda: BrokenClipboard())
        )
        window.paste_qr_image()
    assert not window.qr_form.decoding and window.qr_form.entry is None
    assert (
        window.qr_form.error_source
        == "Could not read the image. Choose another image and try again."
    )
    assert path.read_bytes() == before
    assert window.session.vault is not None
    assert "SYNTHETIC private" not in str(capsys.readouterr())
    try:
        clipboard.setImage(image_for())
        window.paste_qr_image()
        wait_until(lambda: not window.qr_form.decoding)
        assert window.qr_form.entry is not None
    finally:
        clipboard.clear()


@pytest.mark.parametrize("fail", [False, True])
def test_clipboard_nested_lock_cannot_restore_preview_or_error(form, monkeypatch, fail):
    window, path, _, _ = form
    before = path.read_bytes()
    window.show_qr_form()

    class LockingClipboard:
        def image(self):
            window.lock_session()
            if fail:
                raise RuntimeError("SYNTHETIC clipboard provider failed after lock")
            return image_for()

    monkeypatch.setattr(
        QApplication, "clipboard", staticmethod(lambda: LockingClipboard())
    )
    window.paste_qr_image()
    assert window.session.vault is None
    assert not window.qr_form.decoding
    assert window.qr_form.entry is None and not window.qr_form.error_source
    assert path.read_bytes() == before


def begin(window, source=None):
    window.show_qr_form()
    panel = window.qr_form
    panel.start(image_for() if source is None else source)
    wait_until(lambda: not panel.decoding)
    assert panel.entry is not None, panel.error_source
    return panel


@pytest.mark.parametrize("extension", ["png", "jpg"])
def test_real_decoder_and_image_reader_preserve_parameters(tmp_path, extension):
    path = tmp_path / f"synthetic.{extension}"
    assert image_for().save(str(path))
    result = decode_image(read_image(path))
    assert result == dict(
        issuer="Synthetic",
        label="qr-account",
        secret=SECRET,
        algorithm="SHA512",
        digits=8,
        period=45,
    )


@pytest.mark.parametrize(
    "value",
    [
        "https://example.invalid/",
        "otpauth://hotp/Synthetic?secret=" + SECRET,
        URI + "&digits=6",
        URI.replace("SHA512", "MD5"),
        URI.replace(SECRET, "INVALID!"),
        URI.replace("period=45", "period=0"),
    ],
)
def test_unsupported_provisioning_has_fixed_error(value):
    with pytest.raises(QrInputError, match=INVALID_QR):
        decode_image(image_for(value))


def test_no_and_multiple_qr_are_not_arbitrarily_selected():
    image = QImage(800, 600, QImage.Format.Format_RGB32)
    image.fill(Qt.GlobalColor.white)
    with pytest.raises(QrInputError, match="No readable"):
        decode_image(image)
    qr = image_for("otpauth://totp/Synthetic:a?secret=" + SECRET)
    painter = QPainter(image)
    painter.drawImage(10, 10, qr)
    painter.drawImage(400, 10, image_for("otpauth://totp/Synthetic:b?secret=" + SECRET))
    painter.end()
    with pytest.raises(QrInputError, match="Several QR"):
        decode_image(image)


@pytest.mark.parametrize("size", [(8193, 10), (4001, 4000), (0, 100)])
def test_pixel_limits_before_decoding(size):
    with pytest.raises(QrInputError):
        check_size(*size)


def test_invalid_unsupported_large_and_directory_inputs(tmp_path, monkeypatch):
    path = tmp_path / "synthetic.png"
    path.write_bytes(b"not an image")
    with pytest.raises(QrInputError, match=IMAGE_ERROR):
        read_image(path)
    bmp = tmp_path / "disguised.png"
    assert image_for().save(str(bmp), "BMP")
    with pytest.raises(QrInputError, match=IMAGE_ERROR):
        read_image(bmp)
    with pytest.raises(QrInputError, match=IMAGE_ERROR):
        read_image(tmp_path)
    monkeypatch.setattr(qr_import, "MAX_FILE_BYTES", 4)
    with pytest.raises(QrInputError, match=SIZE_ERROR):
        read_image(path)


def test_confirmed_import_corrected_labels_and_persistence(form):
    window, path, _, _ = form
    before = path.read_bytes()
    panel = begin(window)
    assert path.read_bytes() == before
    assert panel.password.echoMode() == QLineEdit.EchoMode.Password
    assert not panel.findChildren(QLineEdit)[-1].text()
    assert SECRET not in panel.parameters.text()
    panel.issuer.setText("Corrected service")
    panel.name.setText("Corrected account")
    panel.password.setText(PASSWORD)
    panel.save.click()
    assert not panel.password.text()
    wait_until(lambda: not window.session.busy)
    assert window.session.failure is None
    entry = Vault.load(path, PASSWORD).entries[-1]
    assert (
        entry.issuer,
        entry.account_name,
        entry.secret,
        entry.algorithm,
        entry.digits,
        entry.period,
    ) == ("Corrected service", "Corrected account", SECRET, "SHA512", 8, 45)
    assert panel.entry is None and window._form_pages.currentIndex() == 2


@pytest.mark.parametrize("mode", ["password", "duplicate", "empty"])
def test_refused_save_preserves_file_and_preview(form, mode):
    window, path, _, _ = form
    panel = begin(window)
    before = path.read_bytes()
    panel.password.setText("synthetic wrong" if mode == "password" else PASSWORD)
    if mode == "duplicate":
        panel.name.setText("existing-0")
    if mode == "empty":
        panel.issuer.clear()
    panel.save.click()
    wait_until(lambda: not window.session.busy)
    assert path.read_bytes() == before
    assert panel.entry is not None and panel.error_source
    assert not panel.password.text()


@pytest.mark.parametrize("action", ["cancel", "lock", "navigate"])
def test_cancel_lock_and_navigation_clear_preview(form, action):
    window, path, _, _ = form
    before = path.read_bytes()
    panel = begin(window)
    panel.password.setText(PASSWORD)
    if action == "cancel":
        panel.cancel.click()
    elif action == "lock":
        window.lock_session()
    else:
        window.navigate(1)
    assert panel.entry is None and not panel.password.text() and not panel.name.text()
    assert path.read_bytes() == before


@pytest.mark.parametrize("action", ["cancel", "lock", "close"])
def test_late_decode_never_repopulates_after_cancel_lock_close(
    form, monkeypatch, action
):
    window, path, _, _ = form
    before = path.read_bytes()
    entered, release = threading.Event(), threading.Event()
    original = qr_import.decode_image
    threads = []

    def blocked(image):
        threads.append(threading.get_ident())
        entered.set()
        assert release.wait(10)
        return original(image)

    monkeypatch.setattr(qr_import, "decode_image", blocked)
    window.show_qr_form()
    panel = window.qr_form
    panel.start(image_for())
    try:
        wait_until(entered.is_set)
        assert threads[0] != threading.get_ident()
        if action == "cancel":
            window.cancel_qr()
        elif action == "lock":
            window.lock_session()
        else:
            window.close()
        assert panel.entry is None
    finally:
        release.set()
        wait_until(lambda: not panel.decoding)
    assert panel.entry is None and not panel.password.text()
    assert path.read_bytes() == before


def test_file_dialog_cancel_and_lock_in_nested_loop(form, monkeypatch):
    window, _, _, _ = form
    window.show_qr_form()
    monkeypatch.setattr(QFileDialog, "getOpenFileName", lambda *a: ("", ""))
    window.choose_qr_image()
    assert not window.qr_form.decoding

    def locked(*args):
        window.lock_session()
        return "synthetic.png", ""

    monkeypatch.setattr(QFileDialog, "getOpenFileName", locked)
    window.choose_qr_image()
    assert not window.qr_form.decoding and window.session.vault is None


def test_clipboard_explicit_image_only_and_no_clearing(form):
    window, _, _, _ = form
    clipboard = QApplication.clipboard()
    clipboard.setText("synthetic non-image")
    window.show_qr_form()
    window.paste_qr_image()
    assert window.qr_form.entry is None and window.qr_form.error_source
    assert clipboard.text() == "synthetic non-image"
    clipboard.setImage(image_for())
    window.paste_qr_image()
    wait_until(lambda: not window.qr_form.decoding)
    assert window.qr_form.entry is not None
    window.cancel_qr()
    assert not clipboard.image().isNull()
    clipboard.clear()


def test_oversized_png_header_rejected_before_pixel_allocation(tmp_path):
    path = tmp_path / "oversized.png"
    assert image_for().save(str(path))
    data = bytearray(path.read_bytes())
    data[16:24] = struct.pack(">II", 100_000, 100_000)
    data[29:33] = struct.pack(">I", zlib.crc32(data[12:29]))
    path.write_bytes(data)
    with pytest.raises(QrInputError, match=SIZE_ERROR):
        read_image(path)


def test_decode_exception_never_exposes_provisioning(form, monkeypatch):
    window, _, _, _ = form

    def failed(image):
        raise RuntimeError(URI)

    monkeypatch.setattr(qr_import, "decode_image", failed)
    window.show_qr_form()
    window.qr_form.start(image_for())
    wait_until(lambda: not window.qr_form.decoding)
    assert URI not in window.qr_form.error_source
    assert SECRET not in window.qr_form.error.text()
    assert window.qr_form.entry is None and window.qr_form.error_source


@pytest.mark.parametrize("language", ["en", "pl", "de", "it", "ja"])
def test_live_language_preserves_preview_and_password(form, language):
    window, _, localization, _ = form
    panel = begin(window)
    panel.password.setText(PASSWORD)
    before = dict(panel.entry)
    localization.apply(language)
    QApplication.processEvents()
    assert panel.entry == before and panel.password.text() == PASSWORD
    assert panel.issuer.text() == "Synthetic"
    if language != "en":
        assert panel.choose.text() != "Choose image"
    assert "%1" not in panel.parameters.text()
    assert "SHA512" in panel.parameters.text()


def test_replaced_vault_invalidates_pending_preview(form):
    window, _, _, _ = form
    panel = begin(window)
    window.session.vault = Vault()
    window.session_changed()
    assert panel.entry is None and not window.qr_available()


@pytest.mark.parametrize("mode", ["io", "conflict"])
def test_import_write_failures_preserve_data(form, monkeypatch, mode):
    window, path, _, _ = form
    panel = begin(window)
    if mode == "io":

        def failed(*args, **kwargs):
            raise VaultIOError("synthetic failure")

        monkeypatch.setattr(Vault, "save", failed)
    else:
        other = Vault.load(path, PASSWORD)
        other.add_entry("external", "Synthetic", SECRET)
        other.save(path, PASSWORD)
    before = path.read_bytes()
    panel.password.setText(PASSWORD)
    panel.save.click()
    wait_until(lambda: not window.session.busy)
    assert path.read_bytes() == before
    if mode == "io":
        assert panel.entry is not None and panel.error_source
    else:
        assert window.session.vault is None and panel.entry is None
