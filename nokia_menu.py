"""Vista previa del menú del Nokia 105 desde una copia local o por USB."""

import sys
from datetime import datetime
from pathlib import Path

from PySide6.QtCore import QProcess, Qt
from PySide6.QtWidgets import (
    QApplication, QFileDialog, QHBoxLayout, QLabel, QListWidget, QListWidgetItem,
    QMessageBox, QPushButton, QVBoxLayout, QWidget,
)

from inspect_firmware import DEFAULT_HIDDEN, FLASH_SIZE, menu_label, visible_menu_ids
from firmware_labels import read_firmware_labels


class MenuWindow(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Nokia 105 · Vista previa del menú")
        self.resize(620, 620)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(22, 20, 22, 20)
        layout.setSpacing(12)
        actions = QHBoxLayout()
        self.open_button = QPushButton("Abrir copia…")
        self.usb_button = QPushButton("Leer por USB…")
        self.helper_button = QPushButton("Seleccionar fphelper…")
        self.open_button.clicked.connect(self.choose_backup)
        self.usb_button.clicked.connect(self.read_usb)
        self.helper_button.clicked.connect(self.choose_helper)
        actions.addWidget(self.open_button)
        actions.addWidget(self.usb_button)
        actions.addWidget(self.helper_button)
        layout.addLayout(actions)
        self.status = QLabel("Abre una copia de 4 MiB o conecta el teléfono apagado manteniendo pulsado *.")
        self.status.setTextFormat(Qt.TextFormat.PlainText)
        self.status.setWordWrap(True)
        self.status.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        layout.addWidget(self.status)
        layout.addWidget(QLabel("<b>Marca las entradas que quieres ocultar</b>"))
        self.menu = QListWidget()
        self.menu.setSpacing(2)
        self.menu.itemChanged.connect(self.update_preview)
        layout.addWidget(self.menu)
        self.summary = QLabel()
        self.summary.setWordWrap(True)
        layout.addWidget(self.summary)
        self.reset = QPushButton("Restablecer selección inicial")
        self.reset.clicked.connect(self.reset_selection)
        self.reset.setEnabled(False)
        layout.addWidget(self.reset)
        layout.addWidget(QLabel("Solo vista previa. El teléfono y la copia se conservan intactos."))
        self.reader = QProcess(self)
        self.reader.setProcessChannelMode(QProcess.ProcessChannelMode.MergedChannels)
        self.reader.finished.connect(self.read_finished)
        self.reader.errorOccurred.connect(self.process_error)
        self.backup_path = None
        self.helper = None

    def choose_helper(self):
        path, _ = QFileDialog.getOpenFileName(self, "Seleccionar fphelper", "", "fphelper (fphelper.exe)")
        if path:
            self.helper = Path(path)
            if self.backup_path is not None:
                selection = {
                    self.menu.item(index).data(Qt.ItemDataRole.UserRole): self.menu.item(index).checkState()
                    for index in range(self.menu.count())
                }
                self.load_backup(self.backup_path, selection)

    def choose_backup(self):
        path, _ = QFileDialog.getOpenFileName(self, "Abrir copia", "", "Firmware (*.bin *.img);;Todos (*)")
        if path:
            self.load_backup(Path(path))

    def clear_menu(self):
        self.menu.clear()
        self.summary.clear()
        self.reset.setEnabled(False)

    def load_backup(self, path, selection=None):
        self.backup_path = path
        self.clear_menu()
        try:
            with path.open("rb") as source:
                image = source.read(FLASH_SIZE + 1)
            entries = visible_menu_ids(image)
        except (OSError, ValueError) as error:
            self.status.setText(f"No se pudo abrir la copia. {error}")
            return
        labels = {}
        helper = self.helper or path.with_name("fphelper.exe")
        status = f"TA-1684 · 21.04.17.00 · {len(entries)} entradas\n{path}"
        if helper.is_file():
            try:
                labels = read_firmware_labels(image, helper)
            except (OSError, ValueError) as error:
                status += f"\nNo se pudieron leer los nombres. {error}"
        else:
            status += "\nSelecciona fphelper.exe para leer los nombres del firmware."
        self.status.setText(status)
        self.menu.blockSignals(True)
        for item in entries:
            row = QListWidgetItem(menu_label(item, labels))
            row.setData(Qt.ItemDataRole.UserRole, item)
            default = Qt.CheckState.Checked if item in DEFAULT_HIDDEN else Qt.CheckState.Unchecked
            row.setCheckState(default if selection is None else selection.get(item, default))
            self.menu.addItem(row)
        self.menu.blockSignals(False)
        self.update_preview()
        self.reset.setEnabled(True)

    def reset_selection(self):
        self.menu.blockSignals(True)
        for index in range(self.menu.count()):
            row = self.menu.item(index)
            hidden = row.data(Qt.ItemDataRole.UserRole) in DEFAULT_HIDDEN
            row.setCheckState(Qt.CheckState.Checked if hidden else Qt.CheckState.Unchecked)
        self.menu.blockSignals(False)
        self.update_preview()

    def update_preview(self):
        visible = []
        for index in range(self.menu.count()):
            row = self.menu.item(index)
            if row.checkState() == Qt.CheckState.Unchecked:
                visible.append(row.text())
        hidden = self.menu.count() - len(visible)
        if visible:
            self.summary.setText(f"Para ocultar: {hidden} · Seguirán visibles: {', '.join(visible)}")
        else:
            self.summary.setText("Deja al menos una entrada visible en el menú.")

    def read_usb(self):
        tools = QFileDialog.getExistingDirectory(self, "Carpeta con spd_dump.exe y nor_fdl1.bin")
        if not tools:
            return
        if not all((Path(tools) / name).is_file() for name in ("spd_dump.exe", "nor_fdl1.bin")):
            QMessageBox.warning(self, "Herramientas", "La carpeta debe contener spd_dump.exe y nor_fdl1.bin.")
            return
        name = datetime.now().strftime("Nokia105-%Y%m%d-%H%M%S.bin")
        path, _ = QFileDialog.getSaveFileName(self, "Guardar copia nueva", str(Path.home() / name), "Copia (*.bin)")
        if not path:
            return
        self.destination = Path(path)
        if self.destination.exists():
            QMessageBox.warning(self, "Copia existente", "Elige un nombre nuevo para conservar la copia anterior.")
            return
        self.clear_menu()
        if (Path(tools) / "fphelper.exe").is_file():
            self.helper = Path(tools) / "fphelper.exe"
        self.open_button.setEnabled(False)
        self.usb_button.setEnabled(False)
        self.helper_button.setEnabled(False)
        self.status.setText("Leyendo y verificando la copia… Mantén el teléfono conectado.")
        script = Path(__file__).resolve().with_name("Read-Nokia.ps1")
        self.reader.start("powershell.exe", [
            "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass", "-File", str(script),
            "-ToolDirectory", tools, "-BackupPath", path, "-Python", sys.executable,
        ])

    def process_error(self, error):
        if error == QProcess.ProcessError.FailedToStart:
            self.open_button.setEnabled(True)
            self.usb_button.setEnabled(True)
            self.helper_button.setEnabled(True)
            self.status.setText(f"No se pudo iniciar PowerShell. {self.reader.errorString()}")

    def read_finished(self, code, exit_status):
        self.open_button.setEnabled(True)
        self.usb_button.setEnabled(True)
        self.helper_button.setEnabled(True)
        output = bytes(self.reader.readAllStandardOutput()).decode("utf-8", errors="replace")
        if code == 0 and exit_status == QProcess.ExitStatus.NormalExit:
            self.load_backup(self.destination)
        else:
            detail = output.strip().splitlines()[:2]
            self.status.setText("No se pudo verificar la copia. " + " ".join(detail))

    def closeEvent(self, event):
        if self.reader.state() != QProcess.ProcessState.NotRunning:
            event.ignore()
            self.status.setText("Espera a que termine la lectura antes de cerrar la ventana.")
        else:
            event.accept()


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = MenuWindow()
    if len(sys.argv) == 2:
        window.load_backup(Path(sys.argv[1]))
    window.show()
    sys.exit(app.exec())
