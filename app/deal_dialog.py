"""
deal_dialog.py — Dialog that shows top travel deal results for a vacation.

Three sections (Hotels / Flights / Packages), each showing up to 3 results.
Searches run in a background QThread so the UI stays responsive.
"""

from PyQt5.QtCore import Qt, QThread, QUrl, pyqtSignal
from PyQt5.QtGui import QDesktopServices, QFont
from PyQt5.QtWidgets import (
    QDialog,
    QFrame,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

import app.config_manager as cfg
from app import deal_search


# ---------------------------------------------------------------------------
# Background search worker
# ---------------------------------------------------------------------------

class _SearchWorker(QThread):
    """Runs the three SerpAPI searches off the main thread."""

    results_ready = pyqtSignal(list, list, list)   # hotels, flights, bundles
    error_occurred = pyqtSignal(str)

    def __init__(self, destination, start_date, end_date, api_key, parent=None):
        super().__init__(parent)
        self.destination = destination
        self.start_date = start_date
        self.end_date = end_date
        self.api_key = api_key

    def run(self):
        try:
            hotels = deal_search.search_hotels(
                self.destination, self.start_date, self.end_date, self.api_key
            )
            flights = deal_search.search_flights(
                self.destination, self.start_date, self.end_date, self.api_key
            )
            bundles = deal_search.search_bundles(
                self.destination, self.start_date, self.end_date, self.api_key
            )
            self.results_ready.emit(hotels, flights, bundles)
        except Exception as exc:
            self.error_occurred.emit(str(exc))


# ---------------------------------------------------------------------------
# Individual result card
# ---------------------------------------------------------------------------

class _ResultCard(QFrame):
    """A single result card (hotel or search-result style)."""

    def __init__(self, result: dict, parent=None):
        super().__init__(parent)
        self._result = result
        self._build()

    def _build(self):
        self.setFrameShape(QFrame.NoFrame)
        self.setStyleSheet("""
            QFrame {
                background: #F9F9F9;
                border: 1px solid #E8E8E8;
                border-radius: 6px;
            }
        """)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 8, 10, 8)
        layout.setSpacing(3)

        r = self._result

        if r.get("error"):
            lbl = QLabel(f"⚠️ {r['error']}")
            lbl.setStyleSheet("color: #c0392b; font-size: 9pt; border: none;")
            lbl.setWordWrap(True)
            layout.addWidget(lbl)
            return

        if r.get("empty"):
            lbl = QLabel("No results found for this search.")
            lbl.setStyleSheet("color: #9E9E9E; font-size: 9pt; border: none;")
            layout.addWidget(lbl)
            return

        kind = r.get("type", "")
        if kind == "hotel":
            self._build_hotel(layout, r)
        else:
            self._build_search_result(layout, r)

    # ------------------------------------------------------------------
    def _build_hotel(self, layout, r):
        # Name
        name = r.get("name", "")
        if name:
            lbl = QLabel(name)
            f = QFont()
            f.setBold(True)
            f.setPointSize(9)
            lbl.setFont(f)
            lbl.setStyleSheet("color: #212121; border: none;")
            lbl.setWordWrap(True)
            layout.addWidget(lbl)

        # Rating + price row
        row = QHBoxLayout()

        rating = r.get("rating")
        reviews = r.get("reviews")
        if rating is not None:
            stars = "★" * int(round(rating)) + "☆" * (5 - int(round(rating)))
            txt = f"{stars}  {rating:.1f}"
            if reviews:
                txt += f"  ({reviews:,} reviews)"
            rl = QLabel(txt)
            rl.setStyleSheet("color: #E65100; font-size: 8pt; border: none;")
            row.addWidget(rl)

        row.addStretch()

        price = r.get("price_per_night", "")
        nights = r.get("nights", 1)
        if price:
            pl = QLabel(f"<b>{price}</b> / night")
            pl.setStyleSheet("color: #2E7D32; font-size: 9pt; border: none;")
            row.addWidget(pl)

        layout.addLayout(row)

        # Link
        link = r.get("link", "")
        if link:
            btn = _link_button("View on Google Hotels →", link)
            layout.addWidget(btn)

    # ------------------------------------------------------------------
    def _build_search_result(self, layout, r):
        title = r.get("title", "")
        if title:
            lbl = QLabel(title)
            f = QFont()
            f.setBold(True)
            f.setPointSize(9)
            lbl.setFont(f)
            lbl.setStyleSheet("color: #212121; border: none;")
            lbl.setWordWrap(True)
            layout.addWidget(lbl)

        source = r.get("source", "")
        if source:
            sl = QLabel(source)
            sl.setStyleSheet("color: #1565C0; font-size: 8pt; border: none;")
            layout.addWidget(sl)

        snippet = r.get("snippet", "")
        if snippet:
            short = snippet[:160] + ("…" if len(snippet) > 160 else "")
            snl = QLabel(short)
            snl.setStyleSheet("color: #616161; font-size: 8pt; border: none;")
            snl.setWordWrap(True)
            layout.addWidget(snl)

        link = r.get("link", "")
        if link:
            btn = _link_button("Open →", link)
            layout.addWidget(btn)


def _link_button(text: str, url: str) -> QPushButton:
    btn = QPushButton(text)
    btn.setFlat(True)
    btn.setCursor(Qt.PointingHandCursor)
    btn.setStyleSheet(
        "color: #1565C0; font-size: 8pt; text-align: left;"
        "border: none; padding: 0; text-decoration: underline;"
    )
    btn.clicked.connect(lambda: QDesktopServices.openUrl(QUrl(url)))
    return btn


# ---------------------------------------------------------------------------
# Main dialog
# ---------------------------------------------------------------------------

class DealDialog(QDialog):
    """
    Searches SerpAPI for hotels, flights, and packages for the given vacation
    and displays the top 3 results in each category.
    """

    def __init__(self, vacation: dict, parent=None):
        super().__init__(parent)
        self._vacation = vacation
        self._worker = None

        dest = vacation.get("destination", "").strip() or vacation.get("title", "")
        self.setWindowTitle(f"🔍 Find Deals — {dest}")
        self.setMinimumWidth(540)
        self.setMinimumHeight(520)
        self.resize(560, 620)

        self._build_ui(vacation, dest)

        # Auto-start if key already saved
        if cfg.get_serpapi_key():
            self._key_edit.setText(cfg.get_serpapi_key())
            self._start_search()

    # ------------------------------------------------------------------
    # UI
    # ------------------------------------------------------------------

    def _build_ui(self, vacation: dict, dest: str):
        root = QVBoxLayout(self)
        root.setSpacing(8)
        root.setContentsMargins(12, 12, 12, 12)

        # ── Header ──────────────────────────────────────────────────────
        start = vacation["start_date"]
        end = vacation["end_date"]
        from app.summary_panel import _fmt_range  # reuse the formatter
        header = QLabel(
            f"<b style='font-size:12pt'>{dest}</b><br>"
            f"<span style='color:#616161'>{_fmt_range(start, end)}</span>"
        )
        header.setTextFormat(Qt.RichText)
        root.addWidget(header)

        # ── API key row ──────────────────────────────────────────────────
        key_frame = QFrame()
        key_frame.setStyleSheet(
            "QFrame { background: #FFF8E1; border: 1px solid #FFE082;"
            "border-radius: 6px; }"
        )
        key_layout = QHBoxLayout(key_frame)
        key_layout.setContentsMargins(8, 6, 8, 6)

        key_icon = QLabel("🔑")
        key_layout.addWidget(key_icon)

        key_lbl = QLabel("SerpAPI key:")
        key_lbl.setStyleSheet("font-size: 9pt; border: none; background: transparent;")
        key_layout.addWidget(key_lbl)

        self._key_edit = QLineEdit()
        self._key_edit.setPlaceholderText("Paste your free SerpAPI key…")
        self._key_edit.setEchoMode(QLineEdit.Password)
        self._key_edit.setStyleSheet("background: white; border: 1px solid #BDBDBD; border-radius: 4px;")
        key_layout.addWidget(self._key_edit, 1)

        search_btn = QPushButton("Search")
        search_btn.setStyleSheet(
            "background: #1565C0; color: white; border: none;"
            "border-radius: 4px; padding: 4px 12px; font-size: 9pt;"
        )
        search_btn.clicked.connect(self._on_search_clicked)
        key_layout.addWidget(search_btn)

        root.addWidget(key_frame)

        # Small hint about free key
        hint = QLabel(
            '<a href="https://serpapi.com/users/sign_up" style="color:#1565C0">'
            'Get a free SerpAPI key</a> — 100 searches/month, no credit card.'
        )
        hint.setOpenExternalLinks(True)
        hint.setStyleSheet("font-size: 8pt; color: #616161;")
        root.addWidget(hint)

        # ── Status label ────────────────────────────────────────────────
        self._status_lbl = QLabel("")
        self._status_lbl.setAlignment(Qt.AlignCenter)
        self._status_lbl.setStyleSheet("color: #616161; font-size: 9pt;")
        self._status_lbl.setVisible(False)
        root.addWidget(self._status_lbl)

        # ── Scroll area for results ──────────────────────────────────────
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        root.addWidget(scroll, 1)

        self._results_widget = QWidget()
        self._results_layout = QVBoxLayout(self._results_widget)
        self._results_layout.setContentsMargins(0, 0, 4, 0)
        self._results_layout.setSpacing(10)
        self._results_layout.addStretch()
        scroll.setWidget(self._results_widget)

        # ── Close button ─────────────────────────────────────────────────
        close_btn = QPushButton("Close")
        close_btn.clicked.connect(self.reject)
        root.addWidget(close_btn, alignment=Qt.AlignRight)

    # ------------------------------------------------------------------
    # Actions
    # ------------------------------------------------------------------

    def _on_search_clicked(self):
        key = self._key_edit.text().strip()
        if key:
            cfg.set_serpapi_key(key)
        self._start_search()

    def _start_search(self):
        api_key = self._key_edit.text().strip() or cfg.get_serpapi_key()
        if not api_key:
            self._set_status("⚠️  Please enter your SerpAPI key and click Search.")
            return

        dest = self._vacation.get("destination", "").strip() or self._vacation.get("title", "")

        # Clear previous results
        self._clear_results()
        self._set_status("⏳  Searching for deals — this takes a few seconds…")

        if self._worker and self._worker.isRunning():
            self._worker.quit()
            self._worker.wait()

        self._worker = _SearchWorker(
            dest,
            self._vacation["start_date"],
            self._vacation["end_date"],
            api_key,
            parent=self,
        )
        self._worker.results_ready.connect(self._on_results)
        self._worker.error_occurred.connect(self._on_error)
        self._worker.start()

    # ------------------------------------------------------------------
    # Result handling
    # ------------------------------------------------------------------

    def _on_results(self, hotels: list, flights: list, bundles: list):
        self._status_lbl.setVisible(False)
        self._clear_results()

        self._add_section("🏨  Hotels", hotels)
        self._add_section("✈️  Flights", flights)
        self._add_section("📦  Vacation Packages", bundles)

        self._results_layout.addStretch()

    def _on_error(self, message: str):
        self._set_status(f"⚠️  {message}")

    def _add_section(self, title: str, results: list):
        group = QGroupBox(title)
        group.setStyleSheet("""
            QGroupBox {
                font-weight: bold;
                font-size: 10pt;
                color: #37474F;
                border: 1px solid #CFD8DC;
                border-radius: 8px;
                margin-top: 10px;
                padding-top: 14px;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 12px;
                padding: 0 6px;
            }
        """)
        grp_layout = QVBoxLayout(group)
        grp_layout.setSpacing(6)
        grp_layout.setContentsMargins(8, 8, 8, 8)

        for r in results[:3]:
            card = _ResultCard(r)
            grp_layout.addWidget(card)

        self._results_layout.addWidget(group)

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    def _clear_results(self):
        while self._results_layout.count():
            item = self._results_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

    def _set_status(self, text: str):
        self._status_lbl.setText(text)
        self._status_lbl.setVisible(True)

    def closeEvent(self, event):
        if self._worker and self._worker.isRunning():
            self._worker.quit()
            self._worker.wait()
        super().closeEvent(event)
