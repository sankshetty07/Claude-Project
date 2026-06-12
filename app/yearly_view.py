"""
yearly_view.py — Yearly overview: 12 mini-month grids in a 3×4 layout.

Clicking a mini-month emits `month_selected(year, month)` so the
main window can switch to the monthly view at that month.
"""

import calendar
from datetime import date

from PyQt5.QtCore import QRect, QSize, Qt, pyqtSignal
from PyQt5.QtGui import QColor, QFont, QPainter
from PyQt5.QtWidgets import (
    QGridLayout,
    QScrollArea,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from app.data_manager import get_date_vacation_map


DAYS_SHORT = ["S", "M", "T", "W", "T", "F", "S"]
MINI_CELL = 20
MINI_HEADER_H = 18
MINI_MONTH_TITLE_H = 22
MINI_PAD = 8


class MiniMonthWidget(QWidget):
    """Paints a single small month grid."""

    clicked = pyqtSignal(int, int)  # (year, month)

    def __init__(self, year: int, month: int, date_map: dict, parent=None):
        super().__init__(parent)
        self._year = year
        self._month = month
        self._date_map = date_map
        w = MINI_CELL * 7 + MINI_PAD * 2
        h = MINI_MONTH_TITLE_H + MINI_HEADER_H + MINI_CELL * 6 + MINI_PAD * 2
        self.setFixedSize(QSize(w, h))

    def update_data(self, date_map: dict) -> None:
        self._date_map = date_map
        self.update()

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        self._paint(painter)

    def _paint(self, painter: QPainter) -> None:
        today = date.today()
        cal = calendar.Calendar(firstweekday=6)
        month_days = cal.monthdayscalendar(self._year, self._month)
        while len(month_days) < 6:
            month_days.append([0] * 7)

        ox = MINI_PAD
        oy = MINI_PAD

        # Month title
        title_font = QFont()
        title_font.setBold(True)
        title_font.setPointSize(9)
        painter.setFont(title_font)
        painter.setPen(QColor("#212121"))
        title_rect = QRect(ox, oy, MINI_CELL * 7, MINI_MONTH_TITLE_H)
        month_name = date(self._year, self._month, 1).strftime("%B %Y")
        painter.drawText(title_rect, Qt.AlignCenter, month_name)

        oy += MINI_MONTH_TITLE_H

        # Day-of-week header
        hdr_font = QFont()
        hdr_font.setPointSize(7)
        painter.setFont(hdr_font)
        painter.setPen(QColor("#888888"))
        for col, ltr in enumerate(DAYS_SHORT):
            r = QRect(ox + col * MINI_CELL, oy, MINI_CELL, MINI_HEADER_H)
            painter.drawText(r, Qt.AlignCenter, ltr)

        oy += MINI_HEADER_H

        # Day cells
        day_font = QFont()
        day_font.setPointSize(7)
        painter.setFont(day_font)

        for row, week in enumerate(month_days):
            for col, day_num in enumerate(week):
                cell = QRect(ox + col * MINI_CELL, oy + row * MINI_CELL, MINI_CELL, MINI_CELL)
                if day_num == 0:
                    continue

                current_date = date(self._year, self._month, day_num)
                vac = self._date_map.get(current_date)

                if vac:
                    painter.fillRect(cell, QColor(vac["color"]))
                    painter.setPen(QColor("#FFFFFF"))
                elif current_date == today:
                    painter.fillRect(cell, QColor("#1565C0"))
                    painter.setPen(QColor("#FFFFFF"))
                else:
                    painter.fillRect(cell, Qt.white)
                    painter.setPen(QColor("#212121"))

                painter.drawText(cell, Qt.AlignCenter, str(day_num))

        # Outer border
        painter.setPen(QColor("#CCCCCC"))
        painter.setBrush(Qt.NoBrush)
        painter.drawRect(
            MINI_PAD - 1,
            MINI_PAD - 1,
            MINI_CELL * 7 + 1,
            MINI_MONTH_TITLE_H + MINI_HEADER_H + MINI_CELL * 6 + 1,
        )

    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.LeftButton:
            self.clicked.emit(self._year, self._month)


class YearlyView(QWidget):
    """
    12 MiniMonthWidgets arranged in a 3-column × 4-row grid.
    Emits month_selected(year, month) when a mini-month is clicked.
    """

    month_selected = pyqtSignal(int, int)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._year = date.today().year
        self._date_map: dict = {}
        self._mini_widgets = []
        self._build_ui()

    def _build_ui(self) -> None:
        outer_layout = QVBoxLayout(self)
        outer_layout.setContentsMargins(0, 0, 0, 0)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        outer_layout.addWidget(scroll)

        container = QWidget()
        self._grid = QGridLayout(container)
        self._grid.setSpacing(12)
        self._grid.setContentsMargins(16, 16, 16, 16)
        scroll.setWidget(container)

        self._build_months()

    def _build_months(self) -> None:
        for w in self._mini_widgets:
            self._grid.removeWidget(w)
            w.deleteLater()
        self._mini_widgets.clear()

        for i in range(12):
            month = i + 1
            mini = MiniMonthWidget(self._year, month, self._date_map)
            mini.clicked.connect(self.month_selected)
            self._grid.addWidget(mini, i // 3, i % 3)
            self._mini_widgets.append(mini)

    def set_year(self, year: int) -> None:
        self._year = year
        self._build_months()

    def refresh(self) -> None:
        """Reload vacation data and repaint all mini-months."""
        self._date_map = get_date_vacation_map()
        for mini in self._mini_widgets:
            mini.update_data(self._date_map)
