"""Storage Advisor dialog; never executes inspection commands."""
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QApplication, QCheckBox, QComboBox, QDialog, QDialogButtonBox,
    QHBoxLayout, QLabel, QLineEdit, QPushButton, QScrollArea, QVBoxLayout, QWidget,
)

from .storage_advisor import DOCUMENTATION, INSPECTIONS, inspection_command


class StorageAdvisorDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Storage Advisor — container storage")
        self.resize(760, 640)
        layout = QVBoxLayout(self)
        intro = QLabel("Understand before you remove. Copy inspection commands into "
                       "your terminal. AppFootprint never executes them or elevates privileges.")
        intro.setWordWrap(True)
        layout.addWidget(intro)
        self.engine = QComboBox()
        self.engine.addItem("Docker", "docker")
        self.engine.addItem("Podman", "podman")
        layout.addWidget(self.engine)
        self.sudo = QCheckBox("Include sudo in copied commands (rootful storage only)")
        layout.addWidget(self.sudo)
        warning = QLabel("Rootless and rootful engines can have separate storage. "
                         "Use sudo only if you intend to inspect rootful storage. "
                         "Bind-mounted host data may not be included in engine totals.")
        warning.setWordWrap(True)
        layout.addWidget(warning)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        body = QWidget()
        rows = QVBoxLayout(body)
        self.fields = []
        for inspection in INSPECTIONS:
            title = QLabel(inspection.title)
            font = title.font()
            font.setBold(True)
            title.setFont(font)
            rows.addWidget(title)
            explanation = QLabel(inspection.explanation)
            explanation.setWordWrap(True)
            rows.addWidget(explanation)
            line = QHBoxLayout()
            field = QLineEdit()
            field.setReadOnly(True)
            field.setAccessibleName(inspection.title + " command")
            button = QPushButton("Copy")
            button.setAccessibleName("Copy " + inspection.title + " command")
            button.clicked.connect(lambda checked=False, f=field:
                                   QApplication.clipboard().setText(f.text()))
            line.addWidget(field, 1)
            line.addWidget(button)
            rows.addLayout(line)
            self.fields.append((inspection, field))
        rows.addStretch()
        scroll.setWidget(body)
        layout.addWidget(scroll, 1)
        self.docs = QLabel()
        self.docs.setTextFormat(Qt.TextFormat.RichText)
        self.docs.setOpenExternalLinks(True)
        layout.addWidget(self.docs)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)
        self.engine.currentIndexChanged.connect(self._engine_changed)
        self.sudo.toggled.connect(self._refresh)
        self._refresh()

    def _engine_changed(self):
        self.sudo.setChecked(False)
        self._refresh()

    def _refresh(self):
        engine = self.engine.currentData()
        for inspection, field in self.fields:
            field.setText(inspection_command(engine, inspection, self.sudo.isChecked()))
        self.docs.setText(f'<a href="{DOCUMENTATION[engine]}">Official documentation</a>')
