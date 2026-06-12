"""
reminder.py — Startup and periodic vacation reminders.
"""

from datetime import date, timedelta

from PyQt5.QtCore import QTimer
from PyQt5.QtWidgets import QMessageBox, QWidget

from app.data_manager import load_vacations

REMINDER_DAYS = 7
CHECK_INTERVAL_MS = 60 * 60 * 1000  # 1 hour


def check_reminders(parent: QWidget = None) -> None:
    """Show a reminder popup for any vacation starting within REMINDER_DAYS days."""
    today = date.today()
    cutoff = today + timedelta(days=REMINDER_DAYS)
    vacations = load_vacations()

    upcoming = [v for v in vacations if today <= v["start_date"] <= cutoff]

    if not upcoming:
        return

    lines = []
    for v in upcoming:
        days_away = (v["start_date"] - today).days
        if days_away == 0:
            label = "TODAY"
        elif days_away == 1:
            label = "tomorrow"
        else:
            label = f"in {days_away} days"
        lines.append(
            f"• {v['title']}  —  starts {label} ({v['start_date'].strftime('%b %d')})"
        )

    msg = QMessageBox(parent)
    msg.setWindowTitle("Upcoming Vacations")
    msg.setIcon(QMessageBox.Information)
    msg.setText("<b>You have upcoming vacation(s):</b>")
    msg.setInformativeText("\n".join(lines))
    msg.setStandardButtons(QMessageBox.Ok)
    msg.exec()


class ReminderTimer:
    """Wraps a QTimer that fires check_reminders every hour."""

    def __init__(self, parent: QWidget = None) -> None:
        self._parent = parent
        self._timer = QTimer()
        self._timer.setInterval(CHECK_INTERVAL_MS)
        self._timer.timeout.connect(self._on_tick)

    def start(self) -> None:
        check_reminders(self._parent)
        self._timer.start()

    def stop(self) -> None:
        self._timer.stop()

    def _on_tick(self) -> None:
        check_reminders(self._parent)
