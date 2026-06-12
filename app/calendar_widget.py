"""
calendar_widget.py — Monthly calendar grid widget.

Features:
- 7-column grid (Sun–Sat) painted with QPainter
- Vacation days filled with the vacation's color
- Multi-day blocks rendered as a connected horizontal band
- Today highlighted with a blue circle border
- Left-click an occupied day → open edit dialog
- Right-click any day → context menu to add a vacation starting that day
"""

import calendar
from datetime import date, timedelta

from PyQt5.QtCore import QRect, QSize, Qt, pyqtSignal
from PyQt5.QtGui import QColor, QFont, QPainter, QPen
from PyQt5.QtWidgets import QMenu, QSizePolicy, QWidget

from app.data_manager import get_date_vacation_map
from app.vacation_dialog import VacationDialog
import app.data_manager as dm


DAYS_HEADER = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"]
HEADER_HEIGHT = 32
CELL_MIN_H = 80
CELL_MIN_W = 90
PADDING = 4
TODAY_COLOR = QColor("#1565C0")
GRID_COLOR = QColor("#CCCCCC")
HEADER_BG = QColor("#F0F0F0")
TEXT_COLOR = QColor("#212121")
VACATION_TEXT_COLOR = QColor("#FFFFFF")


class CalendarWidget(QWidget):
    """
    A custom-painted monthly calendar.
    Emits `vacations_changed` whenever vacation data is mutated so that
    the parent (and yearly view) can refresh.
    """

    vacations_changed = pyqtSignal()

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        today = date.today()
        self._year = today.year
        self._month = today.month
        self._date_map: dict = {}
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.setMinimumSize(QSize(CELL_MIN_W * 7, HEADER_HEIGHT + CELL_MIN_H * 6))
        self.refresh()

    # ------------------------------------------------------------------
    # Public helpers
    # ------------------------------------------------------------------

    def set_month(self, year: int, month: int) -> None:
        self._year = year
        self._month = month
        self.refresh()

    def refresh(self) -> None:
        """Reload vacation data from disk and repaint."""
        self._date_map = get_date_vacation_map()
        self.update()

    # ------------------------------------------------------------------
    # Geometry helpers
    # ------------------------------------------------------------------

    def _cell_rect(self, row: int, col: int) -> QRect:
        w = self.width()
        h = self.height()
        cell_w = w // 7
        available_h = h - HEADER_HEIGHT
        cell_h = available_h // 6
        x = col * cell_w
        y = HEADER_HEIGHT + row * cell_h
        return QRect(x, y, cell_w, cell_h)

    def _sunday_first_grid(self) -> list:
        """
        Return a 6×7 grid of day numbers (0 = empty) with Sunday as first column.
        """
        cal = calendar.Calendar(firstweekday=6)  # 6 = Sunday
        month_days = cal.monthdayscalendar(self._year, self._month)
        while len(month_days) < 6:
            month_days.append([0] * 7)
        return month_days

    def _date_at(self, row: int, col: int):
        """Return the calendar date for a given grid cell, or None if empty."""
        days_grid = self._sunday_first_grid()
        try:
            day_num = days_grid[row][col]
        except IndexError:
            return None
        if day_num == 0:
            return None
        return date(self._year, self._month, day_num)

    def _pos_to_cell(self, x: int, y: int):
        """Return (row, col) for a pixel position, or None if in the header."""
        if y < HEADER_HEIGHT:
            return None
        w = self.width()
        h = self.height()
        cell_w = w // 7
        available_h = h - HEADER_HEIGHT
        cell_h = available_h // 6
        col = x // cell_w
        row = (y - HEADER_HEIGHT) // cell_h
        if row < 0 or row >= 6 or col < 0 or col >= 7:
            return None
        return row, col

    # ------------------------------------------------------------------
    # Paint
    # ------------------------------------------------------------------

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        self._draw_header(painter)
        self._draw_cells(painter)

    def _draw_header(self, painter: QPainter) -> None:
        w = self.width()
        cell_w = w // 7
        painter.fillRect(0, 0, w, HEADER_HEIGHT, HEADER_BG)
        font = QFont()
        font.setBold(True)
        font.setPointSize(9)
        painter.setFont(font)
        painter.setPen(TEXT_COLOR)
        for col, day_name in enumerate(DAYS_HEADER):
            rect = QRect(col * cell_w, 0, cell_w, HEADER_HEIGHT)
            painter.drawText(rect, Qt.AlignCenter, day_name)

    def _draw_cells(self, painter: QPainter) -> None:
        today = date.today()
        days_grid = self._sunday_first_grid()
        w = self.width()
        h = self.height()
        cell_w = w // 7
        available_h = h - HEADER_HEIGHT
        cell_h = available_h // 6

        font_normal = QFont()
        font_normal.setPointSize(10)
        font_bold = QFont()
        font_bold.setBold(True)
        font_bold.setPointSize(10)

        for row in range(6):
            for col in range(7):
                day_num = days_grid[row][col]
                rect = QRect(col * cell_w, HEADER_HEIGHT + row * cell_h, cell_w, cell_h)

                # Background
                if day_num == 0:
                    painter.fillRect(rect, QColor("#F8F8F8"))
                else:
                    current_date = date(self._year, self._month, day_num)
                    vac = self._date_map.get(current_date)
                    if vac:
                        is_start = current_date == vac["start_date"]
                        is_end = current_date == vac["end_date"]
                        self._draw_vacation_band(painter, rect, vac["color"], is_start, is_end)
                    else:
                        painter.fillRect(rect, Qt.white)

                # Grid lines — reset brush first so drawRect never fills cells
                painter.setBrush(Qt.NoBrush)
                painter.setPen(QPen(GRID_COLOR, 1))
                painter.drawRect(rect)

                if day_num == 0:
                    continue

                current_date = date(self._year, self._month, day_num)
                vac = self._date_map.get(current_date)

                # Day number
                is_today = current_date == today
                if is_today:
                    painter.setFont(font_bold)
                    circle_size = min(cell_w, 28)
                    painter.setBrush(TODAY_COLOR)
                    painter.setPen(Qt.NoPen)
                    painter.drawEllipse(
                        rect.x() + PADDING,
                        rect.y() + PADDING,
                        circle_size,
                        circle_size,
                    )
                    painter.setBrush(Qt.NoBrush)  # stop blue from bleeding to next cell
                    painter.setPen(Qt.white)
                else:
                    painter.setFont(font_normal)
                    painter.setPen(VACATION_TEXT_COLOR if vac else TEXT_COLOR)

                num_rect = QRect(
                    rect.x() + PADDING,
                    rect.y() + PADDING,
                    28,
                    28,
                )
                painter.drawText(num_rect, Qt.AlignCenter, str(day_num))

                # Vacation title on the first day of the block
                if vac and current_date == vac["start_date"]:
                    title_rect = QRect(
                        rect.x() + PADDING,
                        rect.y() + 36,
                        rect.width() - PADDING * 2,
                        rect.height() - 40,
                    )
                    painter.setPen(VACATION_TEXT_COLOR)
                    small_font = QFont()
                    small_font.setPointSize(8)
                    painter.setFont(small_font)
                    painter.drawText(
                        title_rect,
                        Qt.AlignLeft | Qt.AlignTop | Qt.TextWordWrap,
                        vac["title"],
                    )

    def _draw_vacation_band(
        self, painter: QPainter, rect: QRect, color_hex: str, is_start: bool, is_end: bool
    ) -> None:
        color = QColor(color_hex)
        band_h = 34
        band_y = rect.y() + 6

        left_x = rect.x() + (6 if is_start else 0)
        right_x = rect.right() - (6 if is_end else 0)
        band_rect = QRect(left_x, band_y, right_x - left_x, band_h)

        painter.setBrush(color)
        painter.setPen(Qt.NoPen)
        if is_start and is_end:
            painter.drawRoundedRect(band_rect, 8, 8)
        elif is_start:
            painter.drawRoundedRect(band_rect, 8, 8)
            painter.drawRect(QRect(band_rect.right() - 8, band_y, 8, band_h))
        elif is_end:
            painter.drawRoundedRect(band_rect, 8, 8)
            painter.drawRect(QRect(band_rect.left(), band_y, 8, band_h))
        else:
            painter.drawRect(band_rect)

        # Fill top/bottom of cell white
        painter.setBrush(Qt.white)
        painter.drawRect(QRect(rect.x(), rect.y(), rect.width(), 6))
        painter.drawRect(QRect(rect.x(), band_y + band_h, rect.width(), rect.height() - band_h - 6))

    # ------------------------------------------------------------------
    # Mouse events
    # ------------------------------------------------------------------

    def mousePressEvent(self, event) -> None:
        cell = self._pos_to_cell(event.x(), event.y())
        if cell is None:
            return
        row, col = cell
        clicked_date = self._date_at(row, col)
        if clicked_date is None:
            return

        if event.button() == Qt.LeftButton:
            vac = self._date_map.get(clicked_date)
            if vac:
                self._open_edit_dialog(vac)

        elif event.button() == Qt.RightButton:
            self._show_context_menu(event.globalPos(), clicked_date)

    def _open_edit_dialog(self, vac: dict) -> None:
        dlg = VacationDialog(self, existing=vac)
        result = dlg.exec()
        if dlg.is_delete:
            dm.delete_vacation(vac["id"])
            self.refresh()
            self.vacations_changed.emit()
        elif result == QDialog.Accepted:
            dm.update_vacation(vac["id"], dlg.get_entry())
            self.refresh()
            self.vacations_changed.emit()

    def _show_context_menu(self, global_pos, clicked_date: date) -> None:
        menu = QMenu(self)
        vac = self._date_map.get(clicked_date)
        if vac:
            edit_action = menu.addAction(f"✏️  Edit \"{vac['title']}\"")
            del_action = menu.addAction("🗑️  Delete this vacation")
            action = menu.exec(global_pos)
            if action == edit_action:
                self._open_edit_dialog(vac)
            elif action == del_action:
                dm.delete_vacation(vac["id"])
                self.refresh()
                self.vacations_changed.emit()
        else:
            add_action = menu.addAction(f"➕  Add vacation starting {clicked_date.strftime('%b %d')}")
            action = menu.exec(global_pos)
            if action == add_action:
                dlg = VacationDialog(self, start_date=clicked_date)
                if dlg.exec() == QDialog.Accepted:
                    dm.add_vacation(dlg.get_entry())
                    self.refresh()
                    self.vacations_changed.emit()


# Needed for exec() result comparison in this module
from PyQt5.QtWidgets import QDialog
