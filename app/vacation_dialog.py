"""
vacation_dialog.py — QDialog for adding and editing vacation entries.
"""

from datetime import date

from PyQt5.QtCore import QDate
from PyQt5.QtGui import QColor
from PyQt5.QtWidgets import (
    QColorDialog,
    QDateEdit,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)


class VacationDialog(QDialog):
    """
    Dialog to create or edit a vacation block.

    Usage
    -----
    # New vacation
    dlg = VacationDialog(parent, start_date=date.today())
    if dlg.exec():
        entry = dlg.get_entry()

    # Edit existing
    dlg = VacationDialog(parent, existing=vacation_dict)
    if dlg.exec():
        entry = dlg.get_entry()
    """

    DEFAULT_COLOR = "#4CAF50"

    def __init__(
        self,
        parent: QWidget = None,
        existing: dict = None,
        start_date: date = None,
    ) -> None:
        super().__init__(parent)
        self._existing = existing
        self._color = existing["color"] if existing else self.DEFAULT_COLOR

        self.setWindowTitle("Edit Vacation" if existing else "Add Vacation")
        self.setMinimumWidth(380)
        self._build_ui(existing, start_date)

    # ------------------------------------------------------------------
    # UI
    # ------------------------------------------------------------------

    def _build_ui(self, existing: dict, start_date: date) -> None:
        layout = QVBoxLayout(self)
        form = QFormLayout()
        layout.addLayout(form)

        # Title
        self._title_edit = QLineEdit()
        self._title_edit.setPlaceholderText("e.g. Beach Trip")
        if existing:
            self._title_edit.setText(existing["title"])
        form.addRow("Title *", self._title_edit)

        # Destination
        self._dest_edit = QLineEdit()
        self._dest_edit.setPlaceholderText("e.g. Paris, France  or  Southeast Asia")
        if existing:
            self._dest_edit.setText(existing.get("destination", ""))
        form.addRow("Destination", self._dest_edit)

        # Start date
        self._start_edit = QDateEdit()
        self._start_edit.setCalendarPopup(True)
        self._start_edit.setDisplayFormat("yyyy-MM-dd")
        if existing:
            d = existing["start_date"]
            self._start_edit.setDate(QDate(d.year, d.month, d.day))
        elif start_date:
            self._start_edit.setDate(QDate(start_date.year, start_date.month, start_date.day))
        else:
            self._start_edit.setDate(QDate.currentDate())
        form.addRow("Start Date *", self._start_edit)

        # End date
        self._end_edit = QDateEdit()
        self._end_edit.setCalendarPopup(True)
        self._end_edit.setDisplayFormat("yyyy-MM-dd")
        if existing:
            d = existing["end_date"]
            self._end_edit.setDate(QDate(d.year, d.month, d.day))
        elif start_date:
            self._end_edit.setDate(QDate(start_date.year, start_date.month, start_date.day))
        else:
            self._end_edit.setDate(QDate.currentDate())
        form.addRow("End Date *", self._end_edit)

        # Color picker
        self._color_btn = QPushButton()
        self._color_btn.setFixedHeight(28)
        self._update_color_button()
        self._color_btn.clicked.connect(self._pick_color)
        form.addRow("Color", self._color_btn)

        # Notes
        self._notes_edit = QTextEdit()
        self._notes_edit.setFixedHeight(80)
        self._notes_edit.setPlaceholderText("Optional notes…")
        if existing:
            self._notes_edit.setPlainText(existing.get("notes", ""))
        form.addRow("Notes", self._notes_edit)

        # Button box
        btn_box = QDialogButtonBox()
        save_btn = btn_box.addButton("Save", QDialogButtonBox.AcceptRole)
        btn_box.addButton("Cancel", QDialogButtonBox.RejectRole)

        if existing:
            delete_btn = btn_box.addButton("Delete", QDialogButtonBox.DestructiveRole)
            delete_btn.setStyleSheet("color: #c0392b;")
            delete_btn.clicked.connect(self._confirm_delete)

        save_btn.clicked.connect(self._validate_and_accept)
        btn_box.rejected.connect(self.reject)
        layout.addWidget(btn_box)

    # ------------------------------------------------------------------
    # Slots
    # ------------------------------------------------------------------

    def _pick_color(self) -> None:
        initial = QColor(self._color)
        chosen = QColorDialog.getColor(initial, self, "Choose Vacation Color")
        if chosen.isValid():
            self._color = chosen.name()
            self._update_color_button()

    def _update_color_button(self) -> None:
        self._color_btn.setStyleSheet(
            f"background-color: {self._color}; border: 1px solid #888; border-radius: 4px;"
        )
        self._color_btn.setText(self._color)

    def _validate_and_accept(self) -> None:
        title = self._title_edit.text().strip()
        if not title:
            QMessageBox.warning(self, "Validation", "Please enter a vacation title.")
            return

        start = self._start_edit.date().toPyDate()
        end = self._end_edit.date().toPyDate()
        if end < start:
            QMessageBox.warning(self, "Validation", "End date must be on or after start date.")
            return

        self.accept()

    def _confirm_delete(self) -> None:
        reply = QMessageBox.question(
            self,
            "Delete Vacation",
            f"Delete \"{self._title_edit.text().strip()}\"?",
            QMessageBox.Yes | QMessageBox.No,
        )
        if reply == QMessageBox.Yes:
            self.done(2)  # Custom return code for delete

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def get_entry(self) -> dict:
        """Return the vacation dict as entered. Does NOT include 'id'."""
        return {
            "title": self._title_edit.text().strip(),
            "destination": self._dest_edit.text().strip(),
            "start_date": self._start_edit.date().toPyDate(),
            "end_date": self._end_edit.date().toPyDate(),
            "color": self._color,
            "notes": self._notes_edit.toPlainText().strip(),
        }

    @property
    def is_delete(self) -> bool:
        """True if the user clicked Delete."""
        return self.result() == 2
