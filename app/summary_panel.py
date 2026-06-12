"""
summary_panel.py — Right-side upcoming vacation summary panel.

Shows upcoming vacations (end_date >= today) as clickable cards.
Clicking a card navigates the calendar to that vacation's start month.
"""

import urllib.parse
from datetime import date

from PyQt5.QtCore import Qt, QUrl, pyqtSignal
from PyQt5.QtGui import QColor, QDesktopServices, QFont
from PyQt5.QtWidgets import (
    QFrame,
    QLabel,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QSpacerItem,
    QVBoxLayout,
    QWidget,
)

import app.data_manager as dm


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _open_maps(destination: str) -> None:
    """Open Google Maps in the default browser for the given destination."""
    query = urllib.parse.quote_plus(destination)
    QDesktopServices.openUrl(QUrl(f"https://www.google.com/maps/search/?api=1&query={query}"))

def _fmt_range(start: date, end: date) -> str:
    """Format a date range compactly."""
    if start == end:
        return start.strftime("%b %d, %Y")
    if start.year == end.year and start.month == end.month:
        return f"{start.strftime('%b %d')}–{end.day}, {end.year}"
    if start.year == end.year:
        return f"{start.strftime('%b %d')} – {end.strftime('%b %d')}, {end.year}"
    return f"{start.strftime('%b %d, %Y')} – {end.strftime('%b %d, %Y')}"


def _duration_label(start: date, end: date) -> str:
    days = (end - start).days + 1
    return f"{days} day{'s' if days != 1 else ''}"


def _text_color_for_bg(hex_color: str) -> str:
    """Return black or white depending on background luminance."""
    try:
        c = QColor(hex_color)
        luminance = 0.299 * c.red() + 0.587 * c.green() + 0.114 * c.blue()
        return "#000000" if luminance > 140 else "#FFFFFF"
    except Exception:
        return "#000000"


# ---------------------------------------------------------------------------
# VacationCard
# ---------------------------------------------------------------------------

class VacationCard(QFrame):
    """
    A single clickable card representing one vacation.
    Emits `clicked(year, month)` when the user presses it.
    """

    clicked = pyqtSignal(int, int)

    def __init__(self, vacation: dict, parent=None):
        super().__init__(parent)
        self._year = vacation["start_date"].year
        self._month = vacation["start_date"].month
        self._build(vacation)

    def _build(self, v: dict) -> None:
        color = v.get("color", "#4CAF50")

        self.setObjectName("VacationCard")
        self.setStyleSheet(f"""
            QFrame#VacationCard {{
                background-color: #FFFFFF;
                border: 1px solid #E0E0E0;
                border-left: 5px solid {color};
                border-radius: 6px;
                margin: 3px 6px;
            }}
            QFrame#VacationCard:hover {{
                background-color: #F5F5F5;
                border-color: #BDBDBD;
                border-left-color: {color};
            }}
        """)
        self.setCursor(Qt.PointingHandCursor)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 8, 10, 8)
        layout.setSpacing(2)

        # Title
        title_lbl = QLabel(v["title"])
        title_font = QFont()
        title_font.setBold(True)
        title_font.setPointSize(10)
        title_lbl.setFont(title_font)
        title_lbl.setStyleSheet("color: #212121; border: none;")
        title_lbl.setWordWrap(True)
        layout.addWidget(title_lbl)

        # Destination (clickable → Google Maps)
        dest = v.get("destination", "").strip()
        if dest:
            dest_btn = QPushButton(f"📍 {dest}")
            dest_btn.setFlat(True)
            dest_btn.setCursor(Qt.PointingHandCursor)
            dest_btn.setStyleSheet(
                "color: #1565C0; text-align: left; font-size: 9pt;"
                "border: none; padding: 0px; text-decoration: underline;"
            )
            dest_btn.clicked.connect(lambda _checked, d=dest: _open_maps(d))
            layout.addWidget(dest_btn)

        # Date range
        range_lbl = QLabel(_fmt_range(v["start_date"], v["end_date"]))
        range_lbl.setStyleSheet("color: #616161; font-size: 9pt; border: none;")
        layout.addWidget(range_lbl)

        # Duration
        dur_lbl = QLabel(_duration_label(v["start_date"], v["end_date"]))
        dur_lbl.setStyleSheet("color: #9E9E9E; font-size: 8pt; border: none;")
        layout.addWidget(dur_lbl)

        # Find Deals button
        deals_btn = QPushButton("🔍 Find Deals")
        deals_btn.setFlat(True)
        deals_btn.setCursor(Qt.PointingHandCursor)
        deals_btn.setStyleSheet(
            "color: #6A1B9A; text-align: left; font-size: 8pt;"
            "border: none; padding: 0px; text-decoration: underline;"
        )
        deals_btn.clicked.connect(lambda _checked, vac=v: self._open_deals(vac))
        layout.addWidget(deals_btn)

    def _open_deals(self, vacation: dict) -> None:
        from app.deal_dialog import DealDialog
        dlg = DealDialog(vacation, self)
        dlg.exec()

    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.LeftButton:
            self.clicked.emit(self._year, self._month)


# ---------------------------------------------------------------------------
# SummaryPanel
# ---------------------------------------------------------------------------

class SummaryPanel(QWidget):
    """
    Right-side panel listing upcoming vacations as clickable cards.
    Emits vacation_selected(year, month) when a card is clicked.
    """

    vacation_selected = pyqtSignal(int, int)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumWidth(200)
        self.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Expanding)
        self._build_ui()
        self.refresh()

    def _build_ui(self) -> None:
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 8, 0, 0)
        outer.setSpacing(0)

        # Header
        header = QLabel("Upcoming Vacations")
        header_font = QFont()
        header_font.setBold(True)
        header_font.setPointSize(11)
        header.setFont(header_font)
        header.setStyleSheet(
            "color: #37474F; padding: 4px 12px 8px 12px;"
            "border-bottom: 1px solid #E0E0E0;"
        )
        outer.addWidget(header)

        # Scroll area
        self._scroll = QScrollArea()
        self._scroll.setWidgetResizable(True)
        self._scroll.setFrameShape(QFrame.NoFrame)
        self._scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        outer.addWidget(self._scroll)

        # Container inside scroll area
        self._container = QWidget()
        self._cards_layout = QVBoxLayout(self._container)
        self._cards_layout.setContentsMargins(0, 8, 0, 8)
        self._cards_layout.setSpacing(4)
        self._scroll.setWidget(self._container)

    def refresh(self) -> None:
        """Reload vacation data and rebuild cards."""
        today = date.today()

        # Load and filter upcoming vacations
        all_vacs = dm.load_vacations()
        upcoming = sorted(
            [v for v in all_vacs if v["end_date"] >= today],
            key=lambda v: v["start_date"],
        )

        # Clear existing cards
        while self._cards_layout.count():
            item = self._cards_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        if not upcoming:
            empty_lbl = QLabel("No upcoming vacations.")
            empty_lbl.setStyleSheet(
                "color: #9E9E9E; font-size: 9pt; padding: 16px 12px;"
            )
            empty_lbl.setAlignment(Qt.AlignCenter)
            empty_lbl.setWordWrap(True)
            self._cards_layout.addWidget(empty_lbl)
        else:
            for v in upcoming:
                card = VacationCard(v)
                card.clicked.connect(self.vacation_selected)
                self._cards_layout.addWidget(card)

        # Push cards to the top
        self._cards_layout.addStretch()
