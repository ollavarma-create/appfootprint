"""Copy-only Storage Advisor; no engine commands are executed."""
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QApplication, QCheckBox, QComboBox, QDialog, QDialogButtonBox,
    QHBoxLayout, QLabel, QLineEdit, QPushButton, QScrollArea,
    QTabWidget, QVBoxLayout, QWidget,
)

from .storage_advisor import (
    DOCUMENTATION, GROUPS, PLACEHOLDERS, command_for_copy, inspection_command,
)


class StorageAdvisorDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Storage Advisor — container storage")
        self.resize(800, 640)
        layout = QVBoxLayout(self)
        intro = QLabel("Understand before you remove. AppFootprint only copies commands; "
                       "it never executes them or elevates privileges.")
        intro.setWordWrap(True)
        layout.addWidget(intro)
        self.engine = QComboBox()
        self.engine.addItem("Docker", "docker")
        self.engine.addItem("Podman", "podman")
        layout.addWidget(self.engine)
        self.sudo = QCheckBox("Include sudo in copied commands (rootful storage only)")
        layout.addWidget(self.sudo)
        warning = QLabel("Rootless and rootful engines can have separate storage. "
                         "Use sudo only if you intend to access rootful storage. "
                         "Bind-mounted host data may not be included in engine totals.")
        warning.setWordWrap(True)
        layout.addWidget(warning)
        tabs = QTabWidget()
        self.fields = []
        descriptions = {
            "Inspection": "Read-only diagnostic commands. Output may contain private data.",
            "Management": "These commands change container state and may interrupt services.",
            "Cleanup": "WARNING: These commands delete data. Verify the target, dependencies "
                       "and backups before running them. No forced or bulk removal is offered.",
        }
        for group, inspections in GROUPS.items():
            scroll = QScrollArea()
            scroll.setWidgetResizable(True)
            body = QWidget()
            rows = QVBoxLayout(body)
            notice = QLabel(descriptions[group])
            notice.setWordWrap(True)
            rows.addWidget(notice)
            for inspection in inspections:
                title = QLabel(inspection.title)
                font = title.font()
                font.setBold(True)
                title.setFont(font)
                rows.addWidget(title)
                explanation = QLabel(inspection.explanation)
                explanation.setWordWrap(True)
                rows.addWidget(explanation)
                target = None
                if inspection.arguments.split()[-1] in PLACEHOLDERS:
                    target = QLineEdit()
                    target.setPlaceholderText(inspection.arguments.split()[-1])
                    target.setAccessibleName(inspection.title + " target name or ID")
                    rows.addWidget(target)
                line = QHBoxLayout()
                field = QLineEdit()
                field.setReadOnly(True)
                field.setAccessibleName(inspection.title + " command")
                button = QPushButton("Copy")
                button.setAccessibleName("Copy " + inspection.title + " command")
                button.clicked.connect(
                    lambda checked=False, f=field: QApplication.clipboard().setText(f.text())
                )
                line.addWidget(field, 1)
                line.addWidget(button)
                rows.addLayout(line)
                self.fields.append((inspection, field, target, button))
                if target is not None:
                    target.textChanged.connect(self._refresh)
            rows.addStretch()
            scroll.setWidget(body)
            tabs.addTab(scroll, group)
        layout.addWidget(tabs, 1)
        self.docs = QLabel()
        self.docs.setTextFormat(Qt.TextFormat.RichText)
        self.docs.setOpenExternalLinks(True)
        layout.addWidget(self.docs)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)
        self.engine.currentIndexChanged.connect(self._engine_changed)
        self.sudo.toggled.connect(self._clear_targets)
        self._refresh()

    def _clear_targets(self):
        for _, _, target, _ in self.fields:
            if target is not None:
                target.clear()
        self._refresh()

    def _engine_changed(self):
        self.sudo.setChecked(False)
        self._clear_targets()

    def _refresh(self):
        engine = self.engine.currentData()
        for inspection, field, target, button in self.fields:
            try:
                command = command_for_copy(engine, inspection, self.sudo.isChecked(),
                                           target.text() if target is not None else "")
            except ValueError:
                field.setText(inspection_command(engine, inspection, self.sudo.isChecked()))
                button.setEnabled(False)
                field.setEnabled(False)
                field.setToolTip("Example only. Enter a valid target name or ID to copy.")
            else:
                field.setEnabled(True)
                field.setToolTip("")
                field.setText(command)
                button.setEnabled(True)
        self.docs.setText(f'<a href="{DOCUMENTATION[engine]}">Official documentation</a>')
