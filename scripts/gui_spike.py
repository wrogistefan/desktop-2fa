"""Technical packaging probe, not the product GUI. Uses only synthetic data."""

import argparse
import json
import sys
import tempfile
from pathlib import Path

from PySide6.QtCore import QThread, QTimer, Signal
from PySide6.QtWidgets import QApplication, QLabel, QPushButton, QVBoxLayout, QWidget

from desktop_2fa.totp.generator import generate
from desktop_2fa.vault import Vault
from desktop_2fa.vault.vault import InvalidPassword


class Probe(QThread):
    completed = Signal(bool)

    def run(self) -> None:
        try:
            # RFC 6238 public test material; never render the generated code.
            secret = "GEZDGNBVGY3TQOJQGEZDGNBVGY3TQOJQ"
            password = "SYNTHETIC packaging probe password, not a credential"
            with tempfile.TemporaryDirectory(prefix="d2fa-gui-spike-") as folder:
                path = Path(folder) / "synthetic-vault.bin"
                vault = Vault()
                vault.add_entry("synthetic-account", "synthetic-service", secret)
                vault.save(path, password)
                loaded = Vault.load(path, password)
                valid = (
                    len(loaded.entries) == 1
                    and generate(loaded.entries[0].secret, timestamp=59, digits=8)
                    == "94287082"
                )
                try:
                    Vault.load(path, "SYNTHETIC wrong password")
                except InvalidPassword:
                    pass
                else:
                    valid = False
            self.completed.emit(valid)
        except Exception:
            # Fixed status only: exception text could contain sensitive inputs.
            self.completed.emit(False)


class Window(QWidget):
    def __init__(self, report: Path | None) -> None:
        super().__init__()
        self.report = report
        self.ticks = 0
        self.finished = False
        self.success = False
        self.timed_out = False
        self.close_pending = False
        self.setWindowTitle("Desktop-2FA — technical packaging probe")
        self.resize(520, 220)
        layout = QVBoxLayout(self)
        layout.addWidget(
            QLabel("Technical probe — synthetic data only. Not product design.")
        )
        self.status = QLabel("Ready. No user vault is accessed.")
        layout.addWidget(self.status)
        self.counter = QLabel("Event loop: 0")
        layout.addWidget(self.counter)
        self.button = QPushButton("Run synthetic vault and TOTP check")
        # QWidget-hosted buttons need this for Return/keypad Enter activation.
        self.button.setAutoDefault(True)
        self.button.setAccessibleName("Run synthetic check")
        self.button.clicked.connect(self.start)
        layout.addWidget(self.button)
        self.worker = Probe(self)
        self.worker.completed.connect(self.completed)
        self.worker.finished.connect(self.thread_finished)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.tick)
        self.timer.start(50)
        if report is not None:
            QTimer.singleShot(100, self.start)
            QTimer.singleShot(60000, self.timeout)

    def start(self) -> None:
        if self.worker.isRunning():
            return
        self.finished = False
        self.success = False
        self.timed_out = False
        self.ticks = 0
        self.button.setEnabled(False)
        self.status.setText("Checking synthetic data in a background thread…")
        self.worker.start()

    def tick(self) -> None:
        self.ticks += 1
        self.counter.setText(f"Event loop: {self.ticks}")

    def completed(self, success: bool) -> None:
        self.success = success
        self.finished = True

    def thread_finished(self) -> None:
        self.button.setEnabled(True)
        self.status.setText(
            "Synthetic check passed." if self.success else "Check failed."
        )
        if self.report is not None:
            self.finish(not self.timed_out and self.success and self.ticks > 0)
        elif self.close_pending:
            self.close()

    def finish(self, success: bool) -> None:
        if self.report is not None:
            try:
                self.report.write_text(
                    json.dumps(
                        {
                            "passed": success,
                            "worker_completed": self.finished,
                            "event_loop_ticks": self.ticks,
                            "frozen": bool(getattr(sys, "frozen", False)),
                            "python": sys.version.split()[0],
                            "scope": "synthetic local probe; not clean-Windows evidence",
                        },
                        indent=2,
                    ),
                    encoding="utf-8",
                )
            except OSError:
                # Never print raw paths or platform exception details.
                print("Could not write synthetic probe report.", file=sys.stderr)
                success = False
        QApplication.exit(0 if success else 1)

    def timeout(self) -> None:
        self.timed_out = True
        if self.worker.isRunning():
            self.status.setText(
                "Probe timed out; waiting for background work before exit."
            )
        else:
            self.finish(False)

    def closeEvent(self, event: object) -> None:
        # Never destroy a running QThread. Defer close until work finishes.
        from PySide6.QtGui import QCloseEvent

        if isinstance(event, QCloseEvent):
            if self.worker.isRunning():
                event.ignore()
                self.status.setText(
                    "Waiting for synthetic background work before close…"
                )
                self.close_pending = True
            else:
                super().closeEvent(event)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--smoke-report", type=Path)
    arguments = parser.parse_args()
    app = QApplication([sys.argv[0]])
    window = Window(arguments.smoke_report)
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
