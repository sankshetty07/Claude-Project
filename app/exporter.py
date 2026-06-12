"""
exporter.py — Export vacation data to iCal (.ics) and PDF formats.
"""

import calendar
from datetime import date, timedelta

from PyQt5.QtWidgets import (
    QDialog,
    QDialogButtonBox,
    QFileDialog,
    QLabel,
    QMessageBox,
    QRadioButton,
    QVBoxLayout,
    QWidget,
)

from app.data_manager import load_vacations


# ---------------------------------------------------------------------------
# iCal Export
# ---------------------------------------------------------------------------

def export_ical(parent: QWidget = None) -> None:
    """Export all vacations to a .ics file chosen by the user."""
    try:
        from icalendar import Calendar, Event, vDate
    except ImportError:
        QMessageBox.critical(
            parent, "Missing Dependency",
            "Please install the 'icalendar' package:\n  pip install icalendar"
        )
        return

    vacations = load_vacations()
    if not vacations:
        QMessageBox.information(parent, "No Data", "No vacation entries to export.")
        return

    path, _ = QFileDialog.getSaveFileName(
        parent, "Export iCal", "vacations.ics", "iCalendar Files (*.ics)"
    )
    if not path:
        return

    cal = Calendar()
    cal.add("prodid", "-//Vacation Calendar//EN")
    cal.add("version", "2.0")

    for v in vacations:
        event = Event()
        event.add("summary", v["title"])
        event.add("dtstart", vDate(v["start_date"]))
        event.add("dtend", vDate(v["end_date"] + timedelta(days=1)))
        if v.get("notes"):
            event.add("description", v["notes"])
        cal.add_component(event)

    try:
        with open(path, "wb") as f:
            f.write(cal.to_ical())
        QMessageBox.information(parent, "Export Complete", f"iCal file saved to:\n{path}")
    except OSError as e:
        QMessageBox.critical(parent, "Export Failed", str(e))


# ---------------------------------------------------------------------------
# PDF Export helpers
# ---------------------------------------------------------------------------

class _ExportScopeDialog(QDialog):
    """Ask the user whether to export the current month or the full year."""

    def __init__(self, current_year: int, current_month: int, parent=None):
        super().__init__(parent)
        self.setWindowTitle("PDF Export Scope")
        layout = QVBoxLayout(self)
        month_name = date(current_year, current_month, 1).strftime("%B %Y")
        layout.addWidget(QLabel("What would you like to export?"))
        self._radio_month = QRadioButton(f"Current month ({month_name})")
        self._radio_month.setChecked(True)
        self._radio_year = QRadioButton(f"Full year ({current_year})")
        layout.addWidget(self._radio_month)
        layout.addWidget(self._radio_year)
        btn = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        btn.accepted.connect(self.accept)
        btn.rejected.connect(self.reject)
        layout.addWidget(btn)

    @property
    def full_year(self) -> bool:
        return self._radio_year.isChecked()


def export_pdf(
    parent: QWidget = None,
    current_year: int = None,
    current_month: int = None,
) -> None:
    """Export vacation calendar to PDF (current month or full year)."""
    try:
        from reportlab.lib.pagesizes import A4, landscape
        from reportlab.lib import colors
        from reportlab.platypus import (
            SimpleDocTemplate, Table, TableStyle,
            Paragraph, Spacer, PageBreak,
        )
        from reportlab.lib.styles import getSampleStyleSheet
        from reportlab.lib.units import cm
    except ImportError:
        QMessageBox.critical(
            parent, "Missing Dependency",
            "Please install the 'reportlab' package:\n  pip install reportlab"
        )
        return

    today = date.today()
    if current_year is None:
        current_year = today.year
    if current_month is None:
        current_month = today.month

    scope_dlg = _ExportScopeDialog(current_year, current_month, parent)
    if scope_dlg.exec() != QDialog.Accepted:
        return

    default_name = (
        f"vacations_{current_year}.pdf"
        if scope_dlg.full_year
        else f"vacations_{current_year}_{current_month:02d}.pdf"
    )
    path, _ = QFileDialog.getSaveFileName(
        parent, "Export PDF", default_name, "PDF Files (*.pdf)"
    )
    if not path:
        return

    vacations = load_vacations()
    date_map: dict = {}
    for v in vacations:
        cur = v["start_date"]
        while cur <= v["end_date"]:
            date_map[cur] = v
            cur += timedelta(days=1)

    from reportlab.lib.pagesizes import A4, landscape
    from reportlab.lib import colors
    from reportlab.platypus import (
        SimpleDocTemplate, Table, TableStyle,
        Paragraph, Spacer, PageBreak,
    )
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.lib.units import cm

    doc = SimpleDocTemplate(
        path,
        pagesize=landscape(A4),
        leftMargin=1.5 * cm, rightMargin=1.5 * cm,
        topMargin=1.5 * cm, bottomMargin=1.5 * cm,
    )
    styles = getSampleStyleSheet()
    elements = []

    months_to_render = range(1, 13) if scope_dlg.full_year else [current_month]

    for idx, month in enumerate(months_to_render):
        month_name = date(current_year, month, 1).strftime("%B %Y")
        elements.append(Paragraph(f"<b>{month_name}</b>", styles["Heading2"]))
        elements.append(Spacer(1, 0.3 * cm))

        cal = calendar.Calendar(firstweekday=6)
        month_days = cal.monthdayscalendar(current_year, month)
        while len(month_days) < 6:
            month_days.append([0] * 7)

        table_data = [["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"]]
        cell_colors = {}

        for r, week in enumerate(month_days):
            row_cells = []
            for c, day_num in enumerate(week):
                if day_num == 0:
                    row_cells.append("")
                else:
                    d = date(current_year, month, day_num)
                    vac = date_map.get(d)
                    if vac:
                        cell_colors[(r + 1, c)] = vac["color"]
                        if d == vac["start_date"]:
                            row_cells.append(f"{day_num}\n{vac['title']}")
                        else:
                            row_cells.append(str(day_num))
                    else:
                        row_cells.append(str(day_num))
                        if d == today:
                            cell_colors[(r + 1, c)] = "#1565C0"
            table_data.append(row_cells)

        col_w = 3.6 * cm
        row_h = 1.6 * cm
        tbl = Table(
            table_data,
            colWidths=[col_w] * 7,
            rowHeights=[0.8 * cm] + [row_h] * 6,
        )

        style_cmds = [
            ("BACKGROUND", (0, 0), (6, 0), colors.HexColor("#F0F0F0")),
            ("FONTNAME", (0, 0), (6, 0), "Helvetica-Bold"),
            ("ALIGN", (0, 0), (-1, -1), "CENTER"),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("FONTSIZE", (0, 0), (-1, -1), 9),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CCCCCC")),
        ]
        for (r, c), hex_col in cell_colors.items():
            bg = colors.HexColor(hex_col)
            style_cmds.append(("BACKGROUND", (c, r), (c, r), bg))
            style_cmds.append(("TEXTCOLOR", (c, r), (c, r), colors.white))

        tbl.setStyle(TableStyle(style_cmds))
        elements.append(tbl)

        # Legend
        month_vacs = [
            v for v in vacations
            if v["start_date"].year == current_year and v["start_date"].month == month
        ]
        if month_vacs:
            elements.append(Spacer(1, 0.3 * cm))
            legend = "  ".join([
                f"■ {v['title']} ({v['start_date'].strftime('%b %d')}–{v['end_date'].strftime('%b %d')})"
                for v in month_vacs
            ])
            elements.append(Paragraph(legend, styles["Normal"]))

        if scope_dlg.full_year and idx < 11:
            elements.append(PageBreak())

    try:
        doc.build(elements)
        QMessageBox.information(parent, "Export Complete", f"PDF saved to:\n{path}")
    except Exception as e:
        QMessageBox.critical(parent, "Export Failed", str(e))
