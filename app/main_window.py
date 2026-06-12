"""
main_window.py — Main application window.
"""

from datetime import date

from PyQt5.QtCore import Qt
from PyQt5.QtGui import QFont
from PyQt5.QtWidgets import (
    QAction,
    QLabel,
    QMainWindow,
    QPushButton,
    QSplitter,
    QTabWidget,
    QToolBar,
    QWidget,
)

from app.calendar_widget import CalendarWidget
from app.yearly_view import YearlyView
from app.vacation_dialog import VacationDialog
from app.reminder import ReminderTimer
from app.summary_panel import SummaryPanel
import app.data_manager as dm
import app.exporter as exporter


class MainWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("🏖️ Vacation Calendar")
        self.setMinimumSize(1050, 650)

        today = date.today()
        self._current_year = today.year
        self._current_month = today.month

        self._build_ui()
        self._build_menu()
        self._build_toolbar()

        self._reminder = ReminderTimer(self)
        self._reminder.start()

    # ------------------------------------------------------------------
    # UI construction
    # ------------------------------------------------------------------

    def _build_ui(self) -> None:
        # --- Calendar tabs (left side) ---
        self._tabs = QTabWidget()

        self._cal = CalendarWidget()
        self._cal.vacations_changed.connect(self._on_vacations_changed)
        self._tabs.addTab(self._cal, "📅  Monthly")

        self._yearly = YearlyView()
        self._yearly.month_selected.connect(self._go_to_month)
        self._tabs.addTab(self._yearly, "🗓️  Yearly")

        self._tabs.currentChanged.connect(self._on_tab_changed)

        # --- Summary panel (right side) ---
        self._summary = SummaryPanel()
        self._summary.vacation_selected.connect(self._go_to_month)

        # --- Splitter as central widget ---
        splitter = QSplitter(Qt.Horizontal)
        splitter.addWidget(self._tabs)
        splitter.addWidget(self._summary)
        splitter.setStretchFactor(0, 1)   # calendar stretches
        splitter.setStretchFactor(1, 0)   # panel keeps preferred size
        splitter.setSizes([700, 240])
        self.setCentralWidget(splitter)

    def _build_menu(self) -> None:
        menubar = self.menuBar()

        file_menu = menubar.addMenu("&File")

        ical_action = QAction("Export → iCal (.ics)", self)
        ical_action.triggered.connect(self._export_ical)
        file_menu.addAction(ical_action)

        pdf_action = QAction("Export → PDF", self)
        pdf_action.triggered.connect(self._export_pdf)
        file_menu.addAction(pdf_action)

        file_menu.addSeparator()

        quit_action = QAction("Quit", self)
        quit_action.setShortcut("Ctrl+Q")
        quit_action.triggered.connect(self.close)
        file_menu.addAction(quit_action)

        vac_menu = menubar.addMenu("&Vacation")

        add_action = QAction("Add Vacation…", self)
        add_action.setShortcut("Ctrl+N")
        add_action.triggered.connect(self._add_vacation)
        vac_menu.addAction(add_action)

    def _build_toolbar(self) -> None:
        toolbar = QToolBar("Navigation")
        toolbar.setMovable(False)
        self.addToolBar(toolbar)

        prev_btn = QPushButton("◀")
        prev_btn.setFixedWidth(32)
        prev_btn.clicked.connect(self._prev_month)
        toolbar.addWidget(prev_btn)

        bold_font = QFont()
        bold_font.setBold(True)
        bold_font.setPointSize(12)

        self._month_label = QLabel()
        self._month_label.setFont(bold_font)
        self._month_label.setAlignment(Qt.AlignCenter)
        self._month_label.setMinimumWidth(160)
        self._update_month_label()
        toolbar.addWidget(self._month_label)

        next_btn = QPushButton("▶")
        next_btn.setFixedWidth(32)
        next_btn.clicked.connect(self._next_month)
        toolbar.addWidget(next_btn)

        toolbar.addSeparator()

        today_btn = QPushButton("Today")
        today_btn.clicked.connect(self._go_to_today)
        toolbar.addWidget(today_btn)

        toolbar.addSeparator()

        add_btn = QPushButton("➕  Add Vacation")
        add_btn.clicked.connect(self._add_vacation)
        toolbar.addWidget(add_btn)

        toolbar.addSeparator()

        self._year_prev_btn = QPushButton("◀ Year")
        self._year_prev_btn.setVisible(False)
        self._year_prev_btn.clicked.connect(self._prev_year)
        toolbar.addWidget(self._year_prev_btn)

        self._year_label = QLabel()
        self._year_label.setFont(bold_font)
        self._year_label.setAlignment(Qt.AlignCenter)
        self._year_label.setMinimumWidth(60)
        self._year_label.setVisible(False)
        toolbar.addWidget(self._year_label)

        self._year_next_btn = QPushButton("Year ▶")
        self._year_next_btn.setVisible(False)
        self._year_next_btn.clicked.connect(self._next_year)
        toolbar.addWidget(self._year_next_btn)

        self._update_year_label()

    # ------------------------------------------------------------------
    # Navigation
    # ------------------------------------------------------------------

    def _prev_month(self) -> None:
        if self._current_month == 1:
            self._current_month = 12
            self._current_year -= 1
        else:
            self._current_month -= 1
        self._sync_monthly_view()

    def _next_month(self) -> None:
        if self._current_month == 12:
            self._current_month = 1
            self._current_year += 1
        else:
            self._current_month += 1
        self._sync_monthly_view()

    def _go_to_today(self) -> None:
        today = date.today()
        self._current_year = today.year
        self._current_month = today.month
        self._tabs.setCurrentIndex(0)
        self._sync_monthly_view()

    def _go_to_month(self, year: int, month: int) -> None:
        self._current_year = year
        self._current_month = month
        self._tabs.setCurrentIndex(0)
        self._sync_monthly_view()

    def _prev_year(self) -> None:
        self._current_year -= 1
        self._yearly.set_year(self._current_year)
        self._update_year_label()

    def _next_year(self) -> None:
        self._current_year += 1
        self._yearly.set_year(self._current_year)
        self._update_year_label()

    def _sync_monthly_view(self) -> None:
        self._cal.set_month(self._current_year, self._current_month)
        self._update_month_label()

    def _update_month_label(self) -> None:
        self._month_label.setText(
            date(self._current_year, self._current_month, 1).strftime("%B %Y")
        )

    def _update_year_label(self) -> None:
        self._year_label.setText(str(self._current_year))

    # ------------------------------------------------------------------
    # Tab switching
    # ------------------------------------------------------------------

    def _on_tab_changed(self, index: int) -> None:
        is_yearly = index == 1
        self._month_label.setVisible(not is_yearly)
        self._year_label.setVisible(is_yearly)
        self._year_prev_btn.setVisible(is_yearly)
        self._year_next_btn.setVisible(is_yearly)

        if is_yearly:
            self._yearly.set_year(self._current_year)
            self._yearly.refresh()
            self._update_year_label()

    # ------------------------------------------------------------------
    # Vacation CRUD
    # ------------------------------------------------------------------

    def _add_vacation(self) -> None:
        dlg = VacationDialog(self)
        if dlg.exec() == VacationDialog.Accepted:
            dm.add_vacation(dlg.get_entry())
            self._refresh_all()

    def _on_vacations_changed(self) -> None:
        self._yearly.refresh()
        self._summary.refresh()

    def _refresh_all(self) -> None:
        self._cal.refresh()
        self._yearly.refresh()
        self._summary.refresh()

    # ------------------------------------------------------------------
    # Export
    # ------------------------------------------------------------------

    def _export_ical(self) -> None:
        exporter.export_ical(self)

    def _export_pdf(self) -> None:
        exporter.export_pdf(self, self._current_year, self._current_month)
